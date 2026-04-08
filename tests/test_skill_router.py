"""
test_skill_router.py
====================
Unit tests for multiskilled call routing logic.
"""

import pytest
from unittest.mock import MagicMock, patch
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "routing"))

from skill_router import resolve_route, _find_available_agents


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_cursor(rows=None, fetchone_val=None):
    cursor = MagicMock()
    cursor.fetchall.return_value = rows or []
    cursor.fetchone.return_value = fetchone_val
    return cursor


def make_conn(cursor):
    conn = MagicMock()
    conn.cursor.return_value = cursor
    return conn


# ── resolve_route ─────────────────────────────────────────────────────────────

class TestResolveRoute:

    def test_returns_none_when_no_candidates(self):
        cursor = make_cursor(rows=[])
        conn   = make_conn(cursor)
        result = resolve_route(conn, "MAIN_MENU", "1")
        assert result is None

    def test_returns_first_candidate_without_language(self):
        candidates = [
            {"inbound_group": "INBOUND_BILLING", "priority": 1,
             "skill_name": "Billing & Payments", "skill_code": "BILLING"}
        ]
        cursor = make_cursor(rows=candidates)
        conn   = make_conn(cursor)
        result = resolve_route(conn, "MAIN_MENU", "1")
        assert result is not None
        assert result["inbound_group"] == "INBOUND_BILLING"
        assert result["skill_code"]    == "BILLING"

    def test_calls_db_with_menu_and_option(self):
        cursor = make_cursor(rows=[])
        conn   = make_conn(cursor)
        resolve_route(conn, "MAIN_MENU", "2")
        cursor.execute.assert_called_once()
        args = cursor.execute.call_args[0][1]
        assert args[0] == "MAIN_MENU"
        assert args[1] == "2"

    def test_tries_language_match_when_lang_given(self):
        candidates = [
            {"inbound_group": "INBOUND_TECH", "priority": 1,
             "skill_name": "Technical Support", "skill_code": "TECH"}
        ]
        cursor = make_cursor(rows=candidates)
        conn   = make_conn(cursor)

        with patch("skill_router._find_available_agents", return_value={
            "inbound_group": "INBOUND_TECH",
            "skill_code": "TECH",
            "skill_name": "Technical Support"
        }) as mock_find:
            result = resolve_route(conn, "MAIN_MENU", "2", language="HINDI")
            mock_find.assert_called_once_with(conn, candidates, "HINDI", None)
            assert result["inbound_group"] == "INBOUND_TECH"

    def test_falls_back_to_first_candidate_if_no_language_match(self):
        candidates = [
            {"inbound_group": "INBOUND_SALES", "priority": 1,
             "skill_name": "Sales", "skill_code": "SALES"}
        ]
        cursor = make_cursor(rows=candidates)
        conn   = make_conn(cursor)

        with patch("skill_router._find_available_agents", return_value=None):
            result = resolve_route(conn, "MAIN_MENU", "3", language="MARATHI")
            assert result["inbound_group"] == "INBOUND_SALES"


# ── _find_available_agents ────────────────────────────────────────────────────

class TestFindAvailableAgents:

    def test_returns_candidate_when_agents_available(self):
        candidates = [
            {"inbound_group": "INBOUND_TECH_HINDI", "priority": 1,
             "skill_code": "TECH", "skill_name": "Technical Support"}
        ]
        cursor = MagicMock()
        cursor.fetchone.return_value = {"available": 3}
        conn = MagicMock()
        conn.cursor.return_value = cursor

        result = _find_available_agents(conn, candidates, language="HINDI", segment=None)
        assert result is not None
        assert result["inbound_group"] == "INBOUND_TECH_HINDI"

    def test_returns_none_when_no_agents_available(self):
        candidates = [
            {"inbound_group": "INBOUND_TECH_HINDI", "priority": 1,
             "skill_code": "TECH", "skill_name": "Technical Support"}
        ]
        cursor = MagicMock()
        cursor.fetchone.return_value = {"available": 0}
        conn = MagicMock()
        conn.cursor.return_value = cursor

        result = _find_available_agents(conn, candidates, language="HINDI", segment=None)
        assert result is None

    def test_returns_none_when_candidates_empty(self):
        conn = MagicMock()
        result = _find_available_agents(conn, [], language="HINDI", segment=None)
        assert result is None

    def test_checks_segment_when_provided(self):
        candidates = [
            {"inbound_group": "INBOUND_PREMIUM", "priority": 1,
             "skill_code": "BILLING", "skill_name": "Billing"}
        ]
        cursor = MagicMock()
        cursor.fetchone.return_value = {"available": 2}
        conn = MagicMock()
        conn.cursor.return_value = cursor

        result = _find_available_agents(conn, candidates, language="ENGLISH", segment="PREMIUM")
        assert result is not None
        # Verify query contained segment filter
        query_used = cursor.execute.call_args[0][0]
        assert "segment" in query_used.lower() or "seg_sk" in query_used
