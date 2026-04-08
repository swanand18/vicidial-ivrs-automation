# Module 1 — IVR Report Automation

## Overview
Automated generation of daily IVR call statistics using cron-driven Python scripts.

## What Gets Reported
- Total inbound calls, answered, abandoned, timeout
- Hourly call volume breakdown (peak hour analysis)
- Agent-wise calls handled, talk time, average handling time
- Queue/inbound group distribution
- Prank/barred call count

## Files
| File | Purpose |
|------|---------|
| `scripts/reports/generate_daily_report.py` | Main report generator (Excel + CSV) |
| `scripts/reports/export_report_email.sh`   | Generates + emails report |
| `sql/queries/daily_ivr_stats.sql`          | Raw SQL queries |
| `sql/queries/agent_utilization.sql`        | Agent utilization with occupancy % |

## Schedule
- **18:30 daily** — auto-generate and email report
- **06:00 daily** — safety run for previous day

## Output
- `/opt/ivrs-reports/output/ivr_report_YYYYMMDD.xlsx`
- `/opt/ivrs-reports/output/agent_report_YYYYMMDD.csv`
