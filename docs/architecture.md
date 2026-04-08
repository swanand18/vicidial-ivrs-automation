# System Architecture

## Overview

The IVRS Automation system sits on top of a standard VICIdial + Asterisk stack. Custom Python scripts, shell scripts, SQL queries, and Asterisk dialplan extensions augment the platform to deliver the 6 automation modules.

---

## Infrastructure Stack

```
┌──────────────────────────────────────────────────────────────────────┐
│                         TELEPHONY LAYER                              │
│                                                                      │
│  PSTN / SIP Trunk / PRI ──► Asterisk PBX ◄── SIP Phones / Softphones│
│                                   │                                  │
│                              VICIdial                                │
│                     (Campaign Mgr / Agent UI / ACD)                  │
└──────────────────────────────────────────────────────────────────────┘
                                    │
                ┌───────────────────┼───────────────────┐
                ▼                   ▼                   ▼
        ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
        │  MySQL DB    │   │  Apache/PHP  │   │  Linux FS    │
        │  (asterisk)  │   │  (VICIdial   │   │  Recordings  │
        │              │   │   Web UI)    │   │  /monitor/   │
        └──────────────┘   └──────────────┘   └──────────────┘
                │
    ┌───────────┴────────────────────────┐
    │       Custom Automation Layer      │
    │                                    │
    │  Python Scripts + Shell Scripts    │
    │  SQL Queries + Cron Jobs           │
    │  Asterisk AGI scripts              │
    └────────────────────────────────────┘
```

---

## Inbound Call Flow

```
Caller dials DID
      │
      ▼
Asterisk receives call
      │
      ▼
[check-business-hours] ─── Outside hours ──► [after-hours-ivr]
      │
   In hours
      │
      ▼
[check-blacklist] ─── Barred ──► [blocked-caller-response]
      │
   Not barred
      │
      ▼
[main-ivr-menu]
  │   │   │   │
  1   2   3   4   (DTMF options)
  │
  ▼
[route-call]
  │
  AGI: skill_router.py
  (resolves inbound group from skill matrix DB)
  │
  ▼
VICIdial Closer Queue
  │
  ▼
Agent answers
  │
  ├── Call recorded ──► /var/spool/asterisk/monitor/
  └── Call logged  ──► vicidial_closer_log
```

---

## Outbound Call Flow

```
CRM / CSV Data Source
      │
      ▼
crm_lead_import.py ──► vicidial_list (DB)
      │
      ▼
campaign_launcher.sh starts campaign
      │
      ▼
VICIdial Predictive / Auto Dialer
      │
      ▼
Call connected ──► Agent screen pops (lead details)
      │
      ▼
Agent updates disposition
      │
      ├── Call recorded
      └── Call logged ──► vicidial_log
```

---

## Reporting Data Flow

```
vicidial_closer_log  ─┐
vicidial_log          ─┤
vicidial_agent_log    ─┤──► generate_daily_report.py ──► Excel + CSV
ivrs_blacklist        ─┤                                   │
ivrs_recording_index  ─┘                                   ▼
                                                  export_report_email.sh
                                                  (sends to recipients)
```

---

## Database Tables Reference

| Table | Source | Purpose |
|-------|--------|---------|
| `vicidial_closer_log` | VICIdial native | Inbound call records |
| `vicidial_log` | VICIdial native | Outbound call records |
| `vicidial_agent_log` | VICIdial native | Agent login/pause/logout |
| `vicidial_list` | VICIdial native | Outbound lead lists |
| `vicidial_campaigns` | VICIdial native | Campaign configuration |
| `vicidial_users` | VICIdial native | Agent profiles |
| `ivrs_blacklist` | **Custom** | Prank/spam caller blacklist |
| `ivrs_blacklist_audit` | **Custom** | Audit trail for blacklist changes |
| `ivrs_call_frequency` | **Custom** | Inbound call frequency tracker |
| `ivrs_skills` | **Custom** | Skills master table |
| `ivrs_agent_skills` | **Custom** | Agent skill assignments |
| `ivrs_option_skill_map` | **Custom** | IVR option → skill routing |
| `ivrs_recording_index` | **Custom** | Voice recording search index |
