#!/usr/bin/env python3
"""
crm_lead_import.py
==================
Imports leads from a CRM CSV export into VICIdial campaign lists
for outbound auto-dialer campaigns.

Supports:
  - CSV file import
  - Duplicate detection (skip already-loaded numbers)
  - Priority scoring
  - Campaign assignment

Usage:
    python3 crm_lead_import.py --file /opt/leads/pending_leads.csv --campaign SALES_JULY
    python3 crm_lead_import.py --file leads.csv --campaign EMI_RECOVERY --dry-run

CSV Format (required columns):
    phone_number, first_name, last_name, city, product, due_amount,
    priority, last_interaction_date, comments
"""

import argparse
import configparser
import csv
import logging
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

# ── Required CSV columns ──────────────────────────────────────────────────────
REQUIRED_COLS = {"phone_number", "first_name", "last_name"}

# ── VICIdial default statuses for new leads ───────────────────────────────────
STATUS_NEW   = "NEW"
STATUS_DNC   = "DNC"

# ── Config & DB ───────────────────────────────────────────────────────────────

def load_config():
    cfg = configparser.ConfigParser()
    db_ini = CONFIG_DIR / "db.ini"
    if not db_ini.exists():
        log.error("db.ini not found. See config/db.example.ini.")
        sys.exit(1)
    cfg.read([str(db_ini), str(CONFIG_DIR / "settings.ini")])
    return cfg


def get_connection(cfg):
    return mysql.connector.connect(
        host     = cfg.get("vicidial_db", "host",     fallback="127.0.0.1"),
        port     = cfg.getint("vicidial_db", "port",  fallback=3306),
        database = cfg.get("vicidial_db", "database", fallback="asterisk"),
        user     = cfg.get("vicidial_db", "user"),
        password = cfg.get("vicidial_db", "password"),
    )


# ── Helpers ───────────────────────────────────────────────────────────────────

def get_or_create_list(cursor, campaign_id: str) -> int:
    """Returns list_id for the campaign, creating one if needed."""
    cursor.execute(
        "SELECT list_id FROM vicidial_lists WHERE campaign_id = %s AND active = 'Y' LIMIT 1",
        (campaign_id,)
    )
    row = cursor.fetchone()
    if row:
        return row["list_id"]

    # Create a new list for today's import
    list_name = f"{campaign_id}_IMPORT_{date.today().strftime('%Y%m%d')}"
    cursor.execute("""
        INSERT INTO vicidial_lists
            (list_id, list_name, campaign_id, active, list_lastcalltime)
        VALUES
            (NULL, %s, %s, 'Y', NOW())
    """, (list_name, campaign_id))
    list_id = cursor.lastrowid
    log.info(f"Created new list: {list_name} (list_id={list_id})")
    return list_id


def is_dnc(cursor, phone: str) -> bool:
    """Check if number is on the Do Not Call list."""
    cursor.execute(
        "SELECT id FROM vicidial_dnc WHERE phone_number = %s LIMIT 1",
        (phone,)
    )
    return cursor.fetchone() is not None


def already_loaded(cursor, phone: str, list_id: int) -> bool:
    """Check if this number is already in the target list."""
    cursor.execute(
        "SELECT lead_id FROM vicidial_list WHERE phone_number = %s AND list_id = %s LIMIT 1",
        (phone, list_id)
    )
    return cursor.fetchone() is not None


def clean_phone(phone: str) -> str:
    """Normalize phone number — digits only, max 15 chars."""
    digits = "".join(c for c in phone if c.isdigit())
    return digits[:15]


# ── Row importer ──────────────────────────────────────────────────────────────

def import_row(cursor, row: dict, list_id: int, campaign_id: str) -> str:
    """
    Inserts a single lead into vicidial_list.
    Returns: 'inserted' | 'duplicate' | 'dnc' | 'invalid'
    """
    phone = clean_phone(row.get("phone_number", ""))
    if not phone or len(phone) < 8:
        return "invalid"

    if is_dnc(cursor, phone):
        return "dnc"

    if already_loaded(cursor, phone, list_id):
        return "duplicate"

    priority = min(max(int(row.get("priority", 5)), 1), 10)

    cursor.execute("""
        INSERT INTO vicidial_list (
            list_id,
            phone_number,
            phone_code,
            first_name,
            last_name,
            address3,
            comments,
            status,
            user,
            called_count,
            priority,
            entry_date
        ) VALUES (
            %s, %s, '91', %s, %s, %s, %s,
            %s, 'VDAD', 0, %s, NOW()
        )
    """, (
        list_id,
        phone,
        row.get("first_name", ""),
        row.get("last_name", ""),
        row.get("city", ""),
        row.get("comments", ""),
        STATUS_NEW,
        priority,
    ))
    return "inserted"


# ── CSV reader ────────────────────────────────────────────────────────────────

def read_csv(filepath: str) -> list[dict]:
    rows = []
    with open(filepath, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = REQUIRED_COLS - set(reader.fieldnames or [])
        if missing:
            log.error(f"CSV missing required columns: {missing}")
            sys.exit(1)
        for row in reader:
            rows.append(row)
    return rows


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Import CRM leads into VICIdial campaign list")
    parser.add_argument("--file",     required=True, help="Path to leads CSV file")
    parser.add_argument("--campaign", required=True, help="VICIdial campaign_id to import into")
    parser.add_argument("--dry-run",  action="store_true", help="Parse and validate without DB insert")
    args = parser.parse_args()

    cfg  = load_config()
    rows = read_csv(args.file)
    log.info(f"Loaded {len(rows)} rows from {args.file}")

    if args.dry_run:
        log.info("Dry run mode — no DB writes will occur")
        stats = {"inserted": 0, "duplicate": 0, "dnc": 0, "invalid": 0}
        for row in rows:
            phone = clean_phone(row.get("phone_number", ""))
            if not phone or len(phone) < 8:
                stats["invalid"] += 1
            else:
                stats["inserted"] += 1
        log.info(f"Dry run result: {stats}")
        return

    conn   = get_connection(cfg)
    cursor = conn.cursor(dictionary=True)

    list_id = get_or_create_list(cursor, args.campaign)
    log.info(f"Importing into campaign={args.campaign}, list_id={list_id}")

    stats = {"inserted": 0, "duplicate": 0, "dnc": 0, "invalid": 0}

    for i, row in enumerate(rows, 1):
        result = import_row(cursor, row, list_id, args.campaign)
        stats[result] += 1
        if i % 500 == 0:
            conn.commit()
            log.info(f"  Progress: {i}/{len(rows)} processed...")

    conn.commit()
    cursor.close()
    conn.close()

    log.info("Import complete.")
    log.info(f"  Inserted  : {stats['inserted']:,}")
    log.info(f"  Duplicates: {stats['duplicate']:,}")
    log.info(f"  DNC skipped: {stats['dnc']:,}")
    log.info(f"  Invalid   : {stats['invalid']:,}")


if __name__ == "__main__":
    main()
