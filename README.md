# 📞 IVRS Automation & Intelligent Contact Center System — VICIdial

> **Enterprise IVR Automation, Smart Call Routing & Revenue Dialer Implementation on VICIdial**

---

## 🏆 Project Overview

This project transforms a standard VICIdial deployment into a **fully automated, intelligent contact center platform**. It covers inbound/outbound call automation, skill-based routing, prank caller barring, voice logging, business-hour IVR scheduling, and CRM-integrated revenue dialers.

---

## 🏗️ Architecture

```
┌───────────────────────────────────────────────────────────────────┐
│                        INBOUND FLOW                               │
│                                                                   │
│  Customer Call → DID → Asterisk → IVR Menu                       │
│                                ↓                                  │
│                     [Business Hour Check]                         │
│                     [Blacklist Check]                             │
│                     [Skill Routing]                               │
│                             ↓                                     │
│                    Agent Queue → Voice Log → Report               │
└───────────────────────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────────────┐
│                        OUTBOUND FLOW                              │
│                                                                   │
│  CRM / DB → Lead Import → VICIdial Campaign                       │
│                                ↓                                  │
│                    Auto / Predictive Dialer                       │
│                             ↓                                     │
│               Agent Screen → Outcome Capture → Report             │
└───────────────────────────────────────────────────────────────────┘
```

---

## 📦 Modules

| # | Module | Description |
|---|--------|-------------|
| 1 | **IVR Report Automation** | Auto-generate daily/weekly call stats via cron |
| 2 | **Multiskilled Agent Routing** | Route calls based on agent skill matrix |
| 3 | **Prank Caller Barring** | Detect and block abusive/spam callers |
| 4 | **Voice Logger** | Record, store, and index all calls |
| 5 | **Pre/Post Work IVR** | Business-hour aware IVR with after-hours handling |
| 6 | **CRM Revenue Dialer** | Outbound auto-dialer integrated with CRM data |

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| Call Platform | VICIdial + Asterisk |
| OS | CentOS / AlmaLinux / Rocky Linux |
| Database | MySQL / MariaDB |
| Web Backend | Apache + PHP |
| Scripting | Bash + Python 3 |
| Scheduler | Cron |
| Telephony | SIP / PRI / GSM Gateway |
| Storage | Local NFS / NAS for voice logs |
| Reports | CSV / Excel via Python `openpyxl` |

---

## 📁 Repository Structure

```
vicidial-ivrs-automation/
├── README.md
├── CHANGELOG.md
├── LICENSE
│
├── docs/
│   ├── architecture.md
│   ├── installation.md
│   ├── module_ivr_reports.md
│   ├── module_skill_routing.md
│   ├── module_prank_barring.md
│   ├── module_voice_logger.md
│   ├── module_business_hours.md
│   └── module_crm_dialer.md
│
├── sql/
│   ├── schema/
│   │   ├── blacklist_table.sql
│   │   └── skill_matrix_table.sql
│   ├── queries/
│   │   ├── daily_ivr_stats.sql
│   │   ├── agent_utilization.sql
│   │   └── prank_detection.sql
│   └── reports/
│       └── revenue_dialer_report.sql
│
├── scripts/
│   ├── reports/
│   │   ├── generate_daily_report.py
│   │   └── export_report_email.sh
│   ├── routing/
│   │   └── skill_router.py
│   ├── barring/
│   │   ├── prank_detector.py
│   │   └── blacklist_manager.sh
│   ├── dialer/
│   │   ├── crm_lead_import.py
│   │   └── campaign_launcher.sh
│   ├── voice_logger/
│   │   ├── recording_cleanup.sh
│   │   └── recording_index.py
│   └── cron/
│       └── crontab.example
│
├── ivr/
│   ├── flows/
│   │   ├── main_menu.conf
│   │   ├── after_hours.conf
│   │   └── blacklisted_caller.conf
│   └── prompts/
│       └── prompts_list.md
│
├── config/
│   ├── settings.example.ini
│   └── db.example.ini
│
├── tests/
│   ├── test_prank_detector.py
│   └── test_skill_router.py
│
└── assets/
    └── call_flow_diagram.png  (see docs/architecture.md)
```

---

## ⚡ Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/vicidial-ivrs-automation.git
cd vicidial-ivrs-automation
```

### 2. Configure Settings

```bash
cp config/settings.example.ini config/settings.ini
cp config/db.example.ini config/db.ini
# Edit both files with your VICIdial DB credentials and paths
nano config/db.ini
```

### 3. Set Up Database Tables

```bash
mysql -u vicidial -p asterisk < sql/schema/blacklist_table.sql
mysql -u vicidial -p asterisk < sql/schema/skill_matrix_table.sql
```

### 4. Install Python Dependencies

```bash
pip3 install -r requirements.txt
```

### 5. Deploy Cron Jobs

```bash
crontab -e
# Paste contents of scripts/cron/crontab.example
```

### 6. Load IVR Dialplans

Copy the `.conf` files from `ivr/flows/` into your Asterisk extensions and reload:

```bash
asterisk -rx "dialplan reload"
```

---

## 📊 Sample Report Output

```
====================================================
  DAILY IVR REPORT — 2025-07-10
====================================================
Total Calls Received     : 1,847
Calls Answered by IVR    : 1,801
Calls Routed to Agents   : 1,623
Abandoned in Queue       : 178
Prank/Barred Calls       : 24
Average Wait Time        : 00:01:43
Average Handling Time    : 00:04:12
Peak Hour                : 11:00–12:00 (312 calls)
====================================================
```

---

## 🔐 Security Notes

- Never commit `config/db.ini` — it is in `.gitignore`
- Restrict MySQL user to `SELECT`, `INSERT`, `UPDATE` only — no `DROP`
- Voice recordings should be stored on a separate secured volume
- Blacklist changes should be audit-logged
- Role-based access for supervisors vs. QA vs. admin

---

## 🧪 Testing

```bash
# Unit tests
python3 -m pytest tests/

# Test prank detection logic only
python3 -m pytest tests/test_prank_detector.py -v

# Test skill routing logic only
python3 -m pytest tests/test_skill_router.py -v
```

---

## 📈 KPIs Improved

- ✅ First Call Resolution (FCR)
- ✅ Average Handling Time (AHT)
- ✅ Agent Occupancy Rate
- ✅ Call Answer Rate
- ✅ Prank Call Reduction
- ✅ Revenue Conversion Rate
- ✅ Manual Reporting Effort (eliminated)

---

## 🤝 Contributing

1. Fork this repo
2. Create your feature branch: `git checkout -b feature/your-feature`
3. Commit changes: `git commit -m "Add: your feature description"`
4. Push: `git push origin feature/your-feature`
5. Open a Pull Request

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 👤 Author

**Your Name**
Telecom / Contact Center Automation Engineer
[LinkedIn](#) | [GitHub](#)

---

> "Built to reduce manual work, improve customer experience, and drive revenue through intelligent call automation."
