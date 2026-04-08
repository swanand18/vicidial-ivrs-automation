"""
test_prank_detector.py
======================
Unit tests for prank caller detection logic.
"""

import pytest
from unittest.mock import MagicMock, patch, call
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "barring"))

from prank_detector import (
    detect_high_frequency,
    detect_short_calls,
    already_blacklisted,
    flag_number,
)


# ── Fixtures ──────────────────────────────────────────────────────────────────

def make_cursor(rows=None):
    cursor = MagicMock()
    cursor.fetchall.return_value = rows or []
    cursor.fetchone.return_value = None
    return cursor


# ── detect_high_frequency ─────────────────────────────────────────────────────

class TestDetectHighFrequency:

    def test_returns_empty_when_no_flagged(self):
        cursor = make_cursor(rows=[])
        result = detect_high_frequency(cursor, call_threshold=8, window_minutes=60)
        assert result == []

    def test_flags_high_frequency_number(self):
        rows = [
            {"phone_number": "9876543210", "call_count": 12,
             "first_call": "2025-07-10 10:00:00", "last_call": "2025-07-10 10:45:00"}
        ]
        cursor = make_cursor(rows=rows)
        result = detect_high_frequency(cursor, call_threshold=8, window_minutes=60)
        assert len(result) == 1
        assert result[0]["phone_number"] == "9876543210"
        assert result[0]["flag_reason"] == "HIGH_FREQUENCY"

    def test_appends_flag_reason_to_each_row(self):
        rows = [
            {"phone_number": "9000000001", "call_count": 9,
             "first_call": "2025-07-10 11:00:00", "last_call": "2025-07-10 11:30:00"},
            {"phone_number": "9000000002", "call_count": 15,
             "first_call": "2025-07-10 11:00:00", "last_call": "2025-07-10 11:55:00"},
        ]
        cursor = make_cursor(rows=rows)
        result = detect_high_frequency(cursor, call_threshold=8, window_minutes=60)
        for r in result:
            assert r["flag_reason"] == "HIGH_FREQUENCY"

    def test_calls_cursor_with_correct_params(self):
        cursor = make_cursor(rows=[])
        detect_high_frequency(cursor, call_threshold=10, window_minutes=30)
        cursor.execute.assert_called_once()
        args = cursor.execute.call_args[0]
        assert args[1] == (30, 10)


# ── detect_short_calls ────────────────────────────────────────────────────────

class TestDetectShortCalls:

    def test_returns_empty_when_no_flagged(self):
        cursor = make_cursor(rows=[])
        result = detect_short_calls(cursor, max_duration_sec=10, short_call_limit=5, window_minutes=60)
        assert result == []

    def test_flags_short_call_spammer(self):
        rows = [
            {"phone_number": "9111111111", "call_count": 7,
             "first_call": "2025-07-10 14:00:00", "last_call": "2025-07-10 14:50:00"}
        ]
        cursor = make_cursor(rows=rows)
        result = detect_short_calls(cursor, max_duration_sec=10, short_call_limit=5, window_minutes=60)
        assert len(result) == 1
        assert result[0]["flag_reason"] == "SHORT_CALL_SPAM"

    def test_calls_cursor_with_correct_params(self):
        cursor = make_cursor(rows=[])
        detect_short_calls(cursor, max_duration_sec=8, short_call_limit=4, window_minutes=45)
        cursor.execute.assert_called_once()
        args = cursor.execute.call_args[0]
        assert args[1] == (45, 8, 4)


# ── already_blacklisted ───────────────────────────────────────────────────────

class TestAlreadyBlacklisted:

    def test_returns_true_if_found(self):
        cursor = make_cursor()
        cursor.fetchone.return_value = {"id": 42}
        assert already_blacklisted(cursor, "9876543210") is True

    def test_returns_false_if_not_found(self):
        cursor = make_cursor()
        cursor.fetchone.return_value = None
        assert already_blacklisted(cursor, "9876543210") is False


# ── flag_number ───────────────────────────────────────────────────────────────

class TestFlagNumber:

    def test_flags_as_review_when_auto_bar_false(self):
        cursor = make_cursor()
        cursor.lastrowid = 1
        flag_number(cursor, "9876543210", "TEST", 5, auto_bar=False)
        insert_call = cursor.execute.call_args_list[0]
        args = insert_call[0][1]
        assert "review" in args

    def test_flags_as_active_when_auto_bar_true(self):
        cursor = make_cursor()
        cursor.lastrowid = 2
        flag_number(cursor, "9876543210", "TEST", 8, auto_bar=True)
        insert_call = cursor.execute.call_args_list[0]
        args = insert_call[0][1]
        assert "active" in args

    def test_writes_audit_log(self):
        cursor = make_cursor()
        cursor.lastrowid = 3
        flag_number(cursor, "9000000099", "reason", 6, auto_bar=False)
        # Should have called execute twice: upsert + audit insert
        assert cursor.execute.call_count == 2
