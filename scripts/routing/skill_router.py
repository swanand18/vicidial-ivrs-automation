#!/usr/bin/env python3
"""
skill_router.py
===============
Resolves the best inbound group / agent pool for a given call
based on:
  - IVR menu selection (DTMF option)
  - Caller language preference
  - Customer segment (PREMIUM / STANDARD)

Used as a helper from Asterisk AGI or called from dialplan logic.

Usage:
    python3 skill_router.py --menu MAIN_MENU --option 2 --lang HINDI --segment PREMIUM
    python3 skill_router.py --menu MAIN_MENU --option 1

Returns:
    JSON: { "inbound_group": "INBOUND_BILLING", "skill_name": "Billing & Payments" }
"""

import argparse
import configparser
import json
import logging
import sys
from pathlib import Path

import mysql.connector

BASE_DIR   = Path(__file__).resolve().parents[2]
CONFIG_DIR = BASE_DIR / "config"

logging.basicConfig(level=logging.WARNING)
log = logging.getLogger(__name__)


def load_config():
    cfg = configparser.ConfigParser()
    cfg.read([str(CONFIG_DIR / "db.ini"), str(CONFIG_DIR / "settings.ini")])
    return cfg


def get_connection(cfg):
    return mysql.connector.connect(
        host     = cfg.get("vicidial_db", "host",     fallback="127.0.0.1"),
        port     = cfg.getint("vicidial_db", "port",  fallback=3306),
        database = cfg.get("vicidial_db", "database", fallback="asterisk"),
        user     = cfg.get("vicidial_db", "user"),
        password = cfg.get("vicidial_db", "password"),
    )


def resolve_route(conn, ivr_menu: str, dtmf_option: str,
                  language: str = None, segment: str = None) -> dict | None:
    """
    Returns the best matching inbound group and skill details
    for the given IVR option.

    Priority logic:
    1. Exact match: option + language + segment
    2. Fallback: option only
    """
    cursor = conn.cursor(dictionary=True)

    # Build candidate query
    query = """
        SELECT
            osm.inbound_group,
            osm.priority,
            s.skill_name,
            s.skill_code
        FROM ivrs_option_skill_map osm
        INNER JOIN ivrs_skills s ON osm.skill_id = s.id
        WHERE osm.ivr_menu    = %s
          AND osm.dtmf_option = %s
          AND s.is_active     = 1
        ORDER BY osm.priority ASC
        LIMIT 10
    """
    cursor.execute(query, (ivr_menu, dtmf_option))
    candidates = cursor.fetchall()
    cursor.close()

    if not candidates:
        return None

    # If language preference passed, try to find a language-specific pool
    if language:
        lang_match = _find_available_agents(conn, candidates, language, segment)
        if lang_match:
            return lang_match

    # Default: first priority match
    chosen = candidates[0]
    return {
        "inbound_group": chosen["inbound_group"],
        "skill_code":    chosen["skill_code"],
        "skill_name":    chosen["skill_name"],
    }


def _find_available_agents(conn, candidates: list, language: str, segment: str) -> dict | None:
    """
    Among candidate inbound groups, find one that has an agent
    with both the required department skill AND the language skill.
    """
    cursor = conn.cursor(dictionary=True)

    for candidate in candidates:
        query = """
            SELECT COUNT(*) AS available
            FROM vicidial_live_agents vla
            INNER JOIN ivrs_agent_skills lang_skill
                ON vla.user = lang_skill.agent_id
               AND lang_skill.is_active = 1
            INNER JOIN ivrs_skills ls
                ON lang_skill.skill_id = ls.id
               AND ls.skill_code = %s
            WHERE vla.status IN ('READY', 'CLOSER')
              AND vla.groups_id = %s
        """
        params = [language, candidate["inbound_group"]]
        if segment:
            query += """
              AND EXISTS (
                SELECT 1 FROM ivrs_agent_skills seg_sk
                INNER JOIN ivrs_skills ss ON seg_sk.skill_id = ss.id
                WHERE seg_sk.agent_id = vla.user
                  AND ss.skill_code = %s
                  AND seg_sk.is_active = 1
              )
            """
            params.append(segment)

        cursor.execute(query, params)
        result = cursor.fetchone()
        if result and result["available"] > 0:
            cursor.close()
            return {
                "inbound_group": candidate["inbound_group"],
                "skill_code":    candidate["skill_code"],
                "skill_name":    candidate["skill_name"],
            }

    cursor.close()
    return None


def main():
    parser = argparse.ArgumentParser(description="Resolve skill-based inbound routing")
    parser.add_argument("--menu",    required=True, help="IVR menu name (e.g. MAIN_MENU)")
    parser.add_argument("--option",  required=True, help="DTMF option pressed by caller")
    parser.add_argument("--lang",    default=None,  help="Caller language skill code (e.g. HINDI)")
    parser.add_argument("--segment", default=None,  help="Customer segment (e.g. PREMIUM)")
    args = parser.parse_args()

    cfg  = load_config()
    conn = get_connection(cfg)

    result = resolve_route(conn, args.menu, args.option, args.lang, args.segment)
    conn.close()

    if result:
        print(json.dumps(result))
    else:
        print(json.dumps({"error": "no_route_found", "inbound_group": "INBOUND_DEFAULT"}))
        sys.exit(1)


if __name__ == "__main__":
    main()
