#!/bin/bash
# ============================================================
# blacklist_manager.sh
# CLI tool to manually add, remove, or list barred numbers
#
# Usage:
#   ./blacklist_manager.sh list
#   ./blacklist_manager.sh add 9876543210 "Abusive caller"
#   ./blacklist_manager.sh remove 9876543210
#   ./blacklist_manager.sh status 9876543210
# ============================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
DB_INI="$BASE_DIR/config/db.ini"

# ── Read DB config ──────────────────────────────────────────

read_db_cfg() {
    local key="$1"
    awk -F= "/^\[vicidial_db\]/{found=1} found && /^$key\s*=/{print \$2; exit}" "$DB_INI" | tr -d ' '
}

DB_HOST=$(read_db_cfg "host")
DB_PORT=$(read_db_cfg "port")
DB_NAME=$(read_db_cfg "database")
DB_USER=$(read_db_cfg "user")
DB_PASS=$(read_db_cfg "password")

MYSQL_CMD="mysql -h$DB_HOST -P$DB_PORT -u$DB_USER -p$DB_PASS $DB_NAME -s -N"

# ── Helpers ─────────────────────────────────────────────────

usage() {
    echo "Usage:"
    echo "  $0 list                         — List all active barred numbers"
    echo "  $0 add   <number> <reason>      — Add number to blacklist"
    echo "  $0 remove <number>              — Remove number from blacklist"
    echo "  $0 status <number>              — Check if number is barred"
    echo "  $0 review                       — List numbers pending review"
    exit 1
}

# ── Commands ────────────────────────────────────────────────

cmd_list() {
    echo "Active blacklisted numbers:"
    echo "─────────────────────────────────────────────────────────────────"
    printf "%-20s %-30s %-12s %-20s\n" "Phone" "Reason" "Status" "Added At"
    echo "─────────────────────────────────────────────────────────────────"
    $MYSQL_CMD -e "
        SELECT phone_number, IFNULL(reason,'(none)'), status, created_at
        FROM ivrs_blacklist
        WHERE status = 'active'
        ORDER BY created_at DESC;" | \
    while IFS=$'\t' read -r phone reason status created; do
        printf "%-20s %-30s %-12s %-20s\n" "$phone" "$reason" "$status" "$created"
    done
    echo "─────────────────────────────────────────────────────────────────"
}

cmd_add() {
    local PHONE="$1"
    local REASON="${2:-Manually added}"
    $MYSQL_CMD -e "
        INSERT INTO ivrs_blacklist (phone_number, reason, status, auto_detected, added_by)
        VALUES ('$PHONE', '$REASON', 'active', 0, '$(whoami)')
        ON DUPLICATE KEY UPDATE
            status     = 'active',
            reason     = '$REASON',
            updated_at = NOW();"
    echo "✅ $PHONE added to blacklist (reason: $REASON)"
}

cmd_remove() {
    local PHONE="$1"
    $MYSQL_CMD -e "
        UPDATE ivrs_blacklist SET status='inactive', updated_at=NOW()
        WHERE phone_number='$PHONE';"
    echo "✅ $PHONE removed from blacklist"
}

cmd_status() {
    local PHONE="$1"
    RESULT=$($MYSQL_CMD -e "
        SELECT status, reason, created_at
        FROM ivrs_blacklist
        WHERE phone_number='$PHONE'
        LIMIT 1;")
    if [[ -z "$RESULT" ]]; then
        echo "ℹ️  $PHONE is NOT in the blacklist"
    else
        echo "Status for $PHONE:"
        echo "$RESULT"
    fi
}

cmd_review() {
    echo "Numbers pending manual review:"
    $MYSQL_CMD -e "
        SELECT phone_number, reason, call_count, created_at
        FROM ivrs_blacklist
        WHERE status='review'
        ORDER BY created_at DESC;" | \
    while IFS=$'\t' read -r phone reason count created; do
        echo "  $phone | calls: $count | reason: $reason | since: $created"
    done
}

# ── Dispatch ────────────────────────────────────────────────

COMMAND="${1:-}"
case "$COMMAND" in
    list)   cmd_list ;;
    add)    [[ $# -lt 2 ]] && usage; cmd_add "$2" "${3:-}" ;;
    remove) [[ $# -lt 2 ]] && usage; cmd_remove "$2" ;;
    status) [[ $# -lt 2 ]] && usage; cmd_status "$2" ;;
    review) cmd_review ;;
    *)      usage ;;
esac
