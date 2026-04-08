#!/bin/bash
# ============================================================
# campaign_launcher.sh
# Activates or pauses a VICIdial outbound campaign via MySQL
#
# Usage:
#   ./campaign_launcher.sh start  SALES_JULY
#   ./campaign_launcher.sh pause  SALES_JULY
#   ./campaign_launcher.sh status SALES_JULY
#   ./campaign_launcher.sh list
# ============================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
DB_INI="$BASE_DIR/config/db.ini"
LOG_FILE="/var/log/vicidial-automation/campaign_launcher.log"

mkdir -p "$(dirname "$LOG_FILE")"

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

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOG_FILE"
}

usage() {
    echo "Usage:"
    echo "  $0 start  <campaign_id>   — Activate campaign"
    echo "  $0 pause  <campaign_id>   — Pause campaign"
    echo "  $0 status <campaign_id>   — Show campaign status"
    echo "  $0 list                   — List all campaigns"
    exit 1
}

# ── Commands ────────────────────────────────────────────────

cmd_start() {
    local CAMP="$1"
    $MYSQL_CMD -e "UPDATE vicidial_campaigns SET active='Y', dial_status='ACTIVE' WHERE campaign_id='$CAMP';"
    log "Campaign STARTED: $CAMP"
    echo "✅ Campaign $CAMP is now ACTIVE"
}

cmd_pause() {
    local CAMP="$1"
    $MYSQL_CMD -e "UPDATE vicidial_campaigns SET active='N', dial_status='PAUSE' WHERE campaign_id='$CAMP';"
    log "Campaign PAUSED: $CAMP"
    echo "⏸️  Campaign $CAMP is now PAUSED"
}

cmd_status() {
    local CAMP="$1"
    RESULT=$($MYSQL_CMD -e "
        SELECT campaign_id, campaign_name, active, dial_status, dial_method,
               hopper_level, auto_dial_level
        FROM vicidial_campaigns
        WHERE campaign_id='$CAMP';" 2>/dev/null)
    if [[ -z "$RESULT" ]]; then
        echo "❌ Campaign '$CAMP' not found."
        exit 1
    fi
    echo "Campaign status for: $CAMP"
    echo "─────────────────────────────────────────────────────"
    echo "$RESULT" | column -t
}

cmd_list() {
    echo "All campaigns:"
    echo "─────────────────────────────────────────────────────────────────────"
    printf "%-20s %-30s %-8s %-12s %-15s\n" "ID" "Name" "Active" "Dial Status" "Dial Method"
    echo "─────────────────────────────────────────────────────────────────────"
    $MYSQL_CMD -e "
        SELECT campaign_id, campaign_name, active, dial_status, dial_method
        FROM vicidial_campaigns
        ORDER BY active DESC, campaign_id;" | \
    while IFS=$'\t' read -r id name active status method; do
        FLAG=""
        [[ "$active" == "Y" ]] && FLAG="▶"
        printf "%-20s %-30s %-8s %-12s %-15s %s\n" "$id" "$name" "$active" "$status" "$method" "$FLAG"
    done
}

# ── Dispatch ────────────────────────────────────────────────

COMMAND="${1:-}"
case "$COMMAND" in
    start)  [[ $# -lt 2 ]] && usage; cmd_start  "$2" ;;
    pause)  [[ $# -lt 2 ]] && usage; cmd_pause  "$2" ;;
    status) [[ $# -lt 2 ]] && usage; cmd_status "$2" ;;
    list)   cmd_list ;;
    *)      usage ;;
esac
