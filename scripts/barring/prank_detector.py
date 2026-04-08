#!/usr/bin/env python3
"""
prank_detector.py
=================
Detects potential prank / spam callers based on:
  - High call frequency (N+ calls in X minutes)
  - Repeated short-duration calls

Optionally auto-bars them if configured, or flags for manual review.

Usage:
    python3 prank_detector.py
    python3 prank_detector.py --dry-run
    python3 prank_detector.py --auto-bar

Config: ../../config/db.ini, ../../config/settings.ini
"""

import argparse
import configparser
import logging
import sys
from datetime import datetime
from pathlib import Path

import mysql.connector

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).resolve().parents[2]
CONFIG_DIR = BASE_DIR / "config"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)


# ── Config ────────────────────────────────────────────────────────────────────

def load_config():
    cfg = configparser.ConfigParser()
    db_ini = CONFIG_DIR / "db.ini"
    settings_ini = CONFIG_DIR / "settings.ini"
    if not db_ini.exists():
        log.error("db.ini missing. See config/db.example.ini.")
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


# ── Detection logic ───────────────────────────────────────────────────────────

def detect_high_frequency(cursor, call_threshold: int, window_minutes: int) -> list[dict]:
    """Numbers with N+ calls in the last X minutes."""
    query = """
        SELECT
            phone_number,
            COUNT(*)       AS call_count,
            MIN(call_time) AS first_call,
            MAX(call_time) AS last_call
        FROM ivrs_call_frequency
        WHERE call_time >= NOW() - INTERVAL %s MINUTE
        GROUP BY phone_number
        HAVING COUNT(*) >= %s
        ORDER BY call_count DESC
    """
    cursor.execute(query, (window_minutes, call_threshold))
    results = cursor.fetchall()
    for r in results:
        r["flag_reason"] = "HIGH_FREQUENCY"
    return results


def detect_short_calls(cursor, max_duration_sec: int, short_call_limit: int, window_minutes: int) -> list[dict]:
    """Numbers with N+ very short calls (likely trolling / hang-ups)."""
    query = """
        SELECT
            phone_number,
            COUNT(*)       AS call_count,
            MIN(call_time) AS first_call,
            MAX(call_time) AS last_call
        FROM ivrs_call_frequency
        WHERE call_time >= NOW() - INTERVAL %s MINUTE
          AND call_duration < %s
        GROUP BY phone_number
        HAVING COUNT(*) >= %s
        ORDER BY call_count DESC
    """
    cursor.execute(query, (window_minutes, max_duration_sec, short_call_limit))
    results = cursor.fetchall()
    for r in results:
        r["flag_reason"] = "SHORT_CALL_SPAM"
    return results


def already_blacklisted(cursor, phone_number: str) -> bool:
    cursor.execute(
        "SELECT id FROM ivrs_blacklist WHERE phone_number = %s AND status = 'active'",
        (phone_number,)
    )
    return cursor.fetchone() is not None


# ── Blacklist action ──────────────────────────────────────────────────────────

def flag_number(cursor, phone: str, reason: str, call_count: int, auto_bar: bool, added_by: str = "system"):
    status = "active" if auto_bar else "review"
    action = "auto_flagged" if auto_bar else "added"

    # Upsert blacklist entry
    cursor.execute("""
        INSERT INTO ivrs_blacklist (phone_number, reason, status, auto_detected, call_count, added_by)
        VALUES (%s, %s, %s, 1, %s, %s)
        ON DUPLICATE KEY UPDATE
            reason     = VALUES(reason),
            status     = VALUES(status),
            call_count = VALUES(call_count),
            updated_at = NOW()
    """, (phone, reason, status, call_count, added_by))

    blacklist_id = cursor.lastrowid

    # Insert audit log
    cursor.execute("""
        INSERT INTO ivrs_blacklist_audit
            (blacklist_id, action, performed_by, new_status, notes)
        VALUES (%s, %s, %s, %s, %s)
    """, (blacklist_id, action, added_by, status, reason))


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Detect and optionally bar prank callers")
    parser.add_argument("--dry-run",  action="store_true", help="Detect but do not write to DB")
    parser.add_argument("--auto-bar", action="store_true", help="Automatically bar flagged numbers")
    args = parser.parse_args()

    cfg             = load_config()
    call_threshold  = cfg.getint("prank_detection", "call_threshold",    fallback=8)
    window_minutes  = cfg.getint("prank_detection", "window_minutes",    fallback=60)
    short_call_sec  = cfg.getint("prank_detection", "short_call_seconds", fallback=10)
    short_call_limit= cfg.getint("prank_detection", "short_call_limit",  fallback=5)
    auto_bar_cfg    = cfg.getboolean("prank_detection", "auto_bar",      fallback=False)

    auto_bar = args.auto_bar or auto_bar_cfg

    log.info(f"Prank detection run | threshold={call_threshold} in {window_minutes}min | auto_bar={auto_bar}")

    conn   = get_connection(cfg)
    cursor = conn.cursor(dictionary=True)

    flagged = []
    flagged.extend(detect_high_frequency(cursor, call_threshold, window_minutes))
    flagged.extend(detect_short_calls(cursor, short_call_sec, short_call_limit, window_minutes))

    if not flagged:
        log.info("No suspicious callers detected.")
        conn.close()
        return

    # Deduplicate — same number might be flagged by both detectors
    seen   = set()
    unique = []
    for item in flagged:
        if item["phone_number"] not in seen:
            seen.add(item["phone_number"])
            unique.append(item)

    log.info(f"Suspicious numbers found: {len(unique)}")

    for entry in unique:
        phone      = entry["phone_number"]
        reason     = f"{entry['flag_reason']} — {entry['call_count']} calls"
        call_count = entry["call_count"]

        if already_blacklisted(cursor, phone):
            log.info(f"  SKIP  {phone} (already barred)")
            continue

        action_label = "BAR" if auto_bar else "FLAG_FOR_REVIEW"
        log.info(f"  {action_label}  {phone} | {reason}")

        if not args.dry_run:
            flag_number(cursor, phone, reason, call_count, auto_bar)

    if not args.dry_run:
        conn.commit()
        log.info("Changes committed to DB.")
    else:
        log.info("Dry run — no DB changes made.")

    cursor.close()
    conn.close()


if __name__ == "__main__":
    main()
