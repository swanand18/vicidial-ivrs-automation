# Module 5 — Pre/Post Work IVR (Business Hour Automation)

## Overview
Routes inbound calls differently depending on whether they arrive during, before, or after business hours — with holiday calendar support.

## Behavior Matrix
| Time | IVR Behavior |
|------|-------------|
| Within business hours | Normal IVR menu → agent routing |
| Before / after hours | After-hours IVR → callback option |
| Public holiday | Holiday IVR → callback option |
| Maintenance window | Can be set manually via Asterisk condition |

## Files
| File | Purpose |
|------|---------|
| `ivr/flows/main_menu.conf` | Time condition check (`[check-business-hours]`) |
| `ivr/flows/after_hours.conf` | After-hours and callback handling |
| `config/settings.ini` | `[business_hours]` section — start_time, end_time, active_days |

## Configuring Business Hours
Edit `config/settings.ini`:
```ini
[business_hours]
start_time   = 09:00
end_time     = 18:00
active_days  = mon,tue,wed,thu,fri,sat
holiday_file = /opt/ivrs-reports/config/holidays.txt
```

Holiday file format (one date per line):
```
2025-08-15
2025-10-02
2025-10-24
```

## After-Hours Caller Options
1. Press 1 → Register callback (stored for next-day follow-up)
2. Press 2 → Hear business hours information
3. Press 9 → Emergency escalation line
