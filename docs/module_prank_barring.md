# Module 3 — Prank Caller Barring

## Overview
Automatically detects and optionally bars prank/spam callers based on call frequency and short-duration call patterns.

## Detection Rules
| Rule | Threshold (configurable) |
|------|--------------------------|
| High frequency | 8+ calls in 60 minutes |
| Short-call spam | 5+ calls under 10 seconds in 60 minutes |

## Modes
- **Flag for review** (`auto_bar = false` in settings.ini): Marks as `status='review'`, supervisor must approve
- **Auto-bar** (`auto_bar = true`): Immediately sets `status='active'` — call is blocked at dialplan level

## Files
| File | Purpose |
|------|---------|
| `scripts/barring/prank_detector.py` | Detection + flagging logic |
| `scripts/barring/blacklist_manager.sh` | CLI to manually add/remove/list |
| `sql/schema/blacklist_table.sql` | Blacklist + audit tables |
| `sql/queries/prank_detection.sql` | Raw detection queries |
| `ivr/flows/blacklisted_caller.conf` | Asterisk response to barred callers |

## Manual Management
```bash
# Add a number
./scripts/barring/blacklist_manager.sh add 9876543210 "Abusive caller"

# Remove a number
./scripts/barring/blacklist_manager.sh remove 9876543210

# View pending review
./scripts/barring/blacklist_manager.sh review
```
