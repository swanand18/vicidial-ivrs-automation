#!/usr/bin/env python3
"""
recording_index.py
==================
Scans the Asterisk recording directory and indexes all call recordings
into a searchable database table.

Enables lookup by:
  - Phone number
  - Agent ID
  - Date range
  - Call duration
  - Campaign

Usage:
    python3 recording_index.py
    python3 recording_index.py --date 2025-07-10
    python3 recording_index.py --scan-dir /var/spool/asterisk/monitor

Table created: ivrs_recording_index
"""

import argparse
import configparser
import logging
import os
import re
import sys
from datetime import datetime, date
from pathlib import Path

import mysql.connector

BASE_DIR   = Path(__file__).resolve().parents[2]
CONFIG_DIR = BASE_DIR / "config"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

# ── Recording filename pattern (VICIdial default) ──────────────────────────
# Format: AGENTID_CAMPAIGNID_PHONE_DATE_TIME.wav
# Example: 1001_SALES_9876543210_20250710-143022.wav
FILENAME_PATTERN = re.compile(
    r"^(?P<agent>\w+)_(?P<campaign>\w+)_(?P<phone>\d+)_(?P<date>\d{8})-(?P<time>\d{6})\.(?:wav|mp3|gsm)$"
)


# ── Config & DB ───────────────────────────────────────────────────────────────

def load_config():
    cfg = configparser.ConfigParser()
    db_ini = CONFIG_DIR / "db.ini"
    settings_ini = CONFIG_DIR / "settings.ini"
    if not db_ini.exists():
        log.error("db.ini not found. See config/db.example.ini.")
        sys.exit(1)
    cfg.read([str(db_ini), str(settings_ini)])
    return cfg


def get_connection(cfg):
    return mysql.connector.connect(
        host     = cfg.get("vicidial_db", "host",     fallback="127.0.0.1"),
        port     = cfg.getint("vicidial_db", "port",  fallback=3306),
        database = cfg.get("vicidial_db", "database", fallback="asterisk"),
        user     = cfg.get("vicidial_db", "user"),
        password = cfg.get("vicidial_db", "password"),
    )


def ensure_index_table(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS `ivrs_recording_index` (
            `id`           INT(11)       NOT NULL AUTO_INCREMENT,
            `filename`     VARCHAR(255)  NOT NULL,
            `full_path`    VARCHAR(512)  NOT NULL,
            `phone_number` VARCHAR(20)   DEFAULT NULL,
            `agent_id`     VARCHAR(20)   DEFAULT NULL,
            `campaign_id`  VARCHAR(50)   DEFAULT NULL,
            `call_date`    DATE          DEFAULT NULL,
            `call_time`    TIME          DEFAULT NULL,
            `file_size_kb` INT(11)       DEFAULT 0,
            `indexed_at`   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (`id`),
            UNIQUE KEY `uq_filename` (`filename`),
            INDEX `idx_phone`    (`phone_number`),
            INDEX `idx_agent`    (`agent_id`),
            INDEX `idx_campaign` (`campaign_id`),
            INDEX `idx_date`     (`call_date`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
          COMMENT='Voice recording index for search and audit'
    """)


def parse_recording_filename(filename: str) -> dict | None:
    match = FILENAME_PATTERN.match(filename)
    if not match:
        return None
    g = match.groupdict()
    try:
        call_date = datetime.strptime(g["date"], "%Y%m%d").date()
        call_time = datetime.strptime(g["time"], "%H%M%S").time()
    except ValueError:
        return None
    return {
        "filename":    filename,
        "agent_id":    g["agent"],
        "campaign_id": g["campaign"],
        "phone_number":g["phone"],
        "call_date":   call_date,
        "call_time":   call_time,
    }


def already_indexed(cursor, filename: str) -> bool:
    cursor.execute(
        "SELECT id FROM ivrs_recording_index WHERE filename = %s LIMIT 1",
        (filename,)
    )
    return cursor.fetchone() is not None


def index_file(cursor, meta: dict, full_path: str, file_size_kb: int):
    cursor.execute("""
        INSERT IGNORE INTO ivrs_recording_index
            (filename, full_path, phone_number, agent_id, campaign_id,
             call_date, call_time, file_size_kb)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        meta["filename"],
        full_path,
        meta["phone_number"],
        meta["agent_id"],
        meta["campaign_id"],
        meta["call_date"],
        meta["call_time"],
        file_size_kb,
    ))


def scan_directory(scan_dir: str, filter_date: date = None) -> list[tuple]:
    """Walk scan_dir and return (filename, full_path, size_kb) tuples."""
    results = []
    for root, dirs, files in os.walk(scan_dir):
        # If filtering by date, only descend into matching date subdirs
        if filter_date:
            date_str = filter_date.strftime("%Y%m%d")
            dirs[:] = [d for d in dirs if date_str in d or d.isdigit()]

        for fname in files:
            if not fname.endswith((".wav", ".mp3", ".gsm")):
                continue
            full_path = os.path.join(root, fname)
            size_kb   = os.path.getsize(full_path) // 1024
            results.append((fname, full_path, size_kb))
    return results


def main():
    parser = argparse.ArgumentParser(description="Index Asterisk call recordings into DB")
    parser.add_argument("--date",      default=None, help="Filter scan to date YYYY-MM-DD")
    parser.add_argument("--scan-dir",  default=None, help="Override recording scan directory")
    args = parser.parse_args()

    cfg         = load_config()
    scan_dir    = args.scan_dir or cfg.get(
        "recordings", "recording_base_path",
        fallback="/var/spool/asterisk/monitor"
    )
    filter_date = datetime.strptime(args.date, "%Y-%m-%d").date() if args.date else None

    log.info(f"Scanning: {scan_dir}")
    if filter_date:
        log.info(f"Date filter: {filter_date}")

    conn   = get_connection(cfg)
    cursor = conn.cursor(dictionary=True)
    ensure_index_table(cursor)
    conn.commit()

    files = scan_directory(scan_dir, filter_date)
    log.info(f"Found {len(files)} recording files")

    stats = {"indexed": 0, "skipped": 0, "unparsed": 0}

    for fname, full_path, size_kb in files:
        meta = parse_recording_filename(fname)
        if not meta:
            stats["unparsed"] += 1
            continue
        if already_indexed(cursor, fname):
            stats["skipped"] += 1
            continue
        meta["full_path"] = full_path
        index_file(cursor, meta, full_path, size_kb)
        stats["indexed"] += 1

        if stats["indexed"] % 200 == 0:
            conn.commit()
            log.info(f"  Indexed {stats['indexed']} files so far...")

    conn.commit()
    cursor.close()
    conn.close()

    log.info("Recording index complete.")
    log.info(f"  New indexed : {stats['indexed']:,}")
    log.info(f"  Already had : {stats['skipped']:,}")
    log.info(f"  Unparsed    : {stats['unparsed']:,}")


if __name__ == "__main__":
    main()
