# Module 4 — Voice Logger

## Overview
Indexes all Asterisk call recordings into a searchable DB table so calls can be found by phone number, agent, date, campaign, or duration.

## Files
| File | Purpose |
|------|---------|
| `scripts/voice_logger/recording_index.py` | Scans recording directory, indexes into DB |
| `scripts/voice_logger/recording_cleanup.sh` | Archives old recordings, purges expired ones |
| `sql/schema/blacklist_table.sql` | Includes `ivrs_recording_index` table definition |

## Searching Recordings (SQL)
```sql
-- Find all calls from a specific number
SELECT filename, full_path, call_date, call_time, agent_id
FROM ivrs_recording_index
WHERE phone_number = '9876543210'
ORDER BY call_date DESC, call_time DESC;

-- Find calls by agent on a date
SELECT * FROM ivrs_recording_index
WHERE agent_id = '1001' AND call_date = '2025-07-10';
```

## Retention Policy
Configured in `config/settings.ini`:
- `retention_days = 90` → recordings older than 90 days move to archive
- `2x retention_days = 180` → recordings older than 180 days are deleted
