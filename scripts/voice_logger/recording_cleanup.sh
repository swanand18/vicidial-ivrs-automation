#!/bin/bash
# ============================================================
# recording_cleanup.sh
# Archives old recordings and removes expired ones.
#
# Policy (from config/settings.ini):
#   retention_days  — keep recordings for N days
#   archive_path    — move older recordings here before delete
#
# Usage:
#   ./recording_cleanup.sh
#   ./recording_cleanup.sh --dry-run
# ============================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
SETTINGS="$BASE_DIR/config/settings.ini"
LOG_FILE="/var/log/vicidial-automation/recording_cleanup.log"

mkdir -p "$(dirname "$LOG_FILE")"

DRY_RUN=false
[[ "${1:-}" == "--dry-run" ]] && DRY_RUN=true

# ── Read settings ──────────────────────────────────────────

read_cfg() {
    local section="$1" key="$2"
    awk -F= "/^\[$section\]/{found=1} found && /^$key\s*=/{print \$2; exit}" "$SETTINGS" | tr -d ' '
}

RECORDING_DIR=$(read_cfg "recordings" "recording_base_path")
ARCHIVE_DIR=$(read_cfg   "recordings" "archive_path")
RETENTION=$(read_cfg     "recordings" "retention_days")
RETENTION="${RETENTION:-90}"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOG_FILE"
}

log "=== Recording Cleanup Start ==="
log "Recording dir : $RECORDING_DIR"
log "Archive dir   : $ARCHIVE_DIR"
log "Retention days: $RETENTION"
$DRY_RUN && log "*** DRY RUN — no changes will be made ***"

# ── Archive recordings older than retention ────────────────

mkdir -p "$ARCHIVE_DIR"

ARCHIVE_COUNT=0
DELETE_COUNT=0
TOTAL_SIZE_SAVED=0

# Find recordings older than retention but newer than 2x retention (archive them)
ARCHIVE_MIN=$((RETENTION))
ARCHIVE_MAX=$((RETENTION * 2))

log "Archiving recordings between ${ARCHIVE_MIN} and ${ARCHIVE_MAX} days old..."

while IFS= read -r -d '' file; do
    REL_PATH="${file#$RECORDING_DIR/}"
    DEST="$ARCHIVE_DIR/$REL_PATH"
    DEST_DIR="$(dirname "$DEST")"

    if $DRY_RUN; then
        log "  [DRY] ARCHIVE: $file → $DEST"
    else
        mkdir -p "$DEST_DIR"
        mv "$file" "$DEST"
    fi
    ARCHIVE_COUNT=$((ARCHIVE_COUNT + 1))
done < <(find "$RECORDING_DIR" -type f \( -name "*.wav" -o -name "*.mp3" -o -name "*.gsm" \) \
         -mtime +"$ARCHIVE_MIN" -mtime -"$ARCHIVE_MAX" -print0 2>/dev/null)

log "Archived: $ARCHIVE_COUNT files"

# ── Delete recordings older than 2x retention ─────────────

log "Deleting archive recordings older than ${ARCHIVE_MAX} days..."

while IFS= read -r -d '' file; do
    FILE_SIZE=$(du -k "$file" 2>/dev/null | cut -f1 || echo 0)
    TOTAL_SIZE_SAVED=$((TOTAL_SIZE_SAVED + FILE_SIZE))

    if $DRY_RUN; then
        log "  [DRY] DELETE: $file (${FILE_SIZE}KB)"
    else
        rm -f "$file"
    fi
    DELETE_COUNT=$((DELETE_COUNT + 1))
done < <(find "$ARCHIVE_DIR" -type f \( -name "*.wav" -o -name "*.mp3" -o -name "*.gsm" \) \
         -mtime +"$ARCHIVE_MAX" -print0 2>/dev/null)

# Remove empty directories
if ! $DRY_RUN; then
    find "$ARCHIVE_DIR" -type d -empty -delete 2>/dev/null || true
    find "$RECORDING_DIR" -type d -empty -delete 2>/dev/null || true
fi

log "Deleted  : $DELETE_COUNT files (~${TOTAL_SIZE_SAVED}KB freed)"
log "=== Recording Cleanup Complete ==="
