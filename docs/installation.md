# Installation Guide

## Prerequisites

- VICIdial fully installed and operational (v2.14+)
- Asterisk 16+ running
- CentOS 7+ / AlmaLinux 8+ / Rocky Linux 8+
- MySQL / MariaDB (comes with VICIdial)
- Python 3.8+
- Git

---

## Step 1 — Clone the Repository

```bash
cd /opt
git clone https://github.com/yourusername/vicidial-ivrs-automation.git
cd vicidial-ivrs-automation
```

---

## Step 2 — Install Python Dependencies

```bash
pip3 install -r requirements.txt
```

If pip3 isn't available:
```bash
yum install python3-pip   # CentOS/AlmaLinux
# or
apt install python3-pip   # Ubuntu/Debian
```

---

## Step 3 — Configure Credentials

```bash
cp config/db.example.ini     config/db.ini
cp config/settings.example.ini config/settings.ini
```

Edit `config/db.ini` with your VICIdial MySQL credentials:
```ini
[vicidial_db]
host     = 127.0.0.1
port     = 3306
database = asterisk
user     = vicidial
password = YOUR_PASSWORD
```

Edit `config/settings.ini` with your environment settings (paths, thresholds, email recipients).

---

## Step 4 — Create Database Tables

```bash
mysql -u vicidial -p asterisk < sql/schema/blacklist_table.sql
mysql -u vicidial -p asterisk < sql/schema/skill_matrix_table.sql
```

Verify tables were created:
```bash
mysql -u vicidial -p asterisk -e "SHOW TABLES LIKE 'ivrs_%';"
```

---

## Step 5 — Create Report Output Directory

```bash
mkdir -p /opt/ivrs-reports/output
mkdir -p /opt/ivrs-reports/leads
mkdir -p /var/log/vicidial-automation
chmod 755 /opt/ivrs-reports/output
chmod 755 /var/log/vicidial-automation
```

---

## Step 6 — Deploy IVR Dialplans

Copy IVR dialplan configs to the Asterisk custom extensions directory:

```bash
cp ivr/flows/main_menu.conf     /etc/asterisk/extensions_custom.conf.d/
cp ivr/flows/after_hours.conf   /etc/asterisk/extensions_custom.conf.d/
cp ivr/flows/blacklisted_caller.conf /etc/asterisk/extensions_custom.conf.d/
```

Include them in your main custom extensions file:
```bash
echo '#include "extensions_custom.conf.d/main_menu.conf"'     >> /etc/asterisk/extensions_custom.conf
echo '#include "extensions_custom.conf.d/after_hours.conf"'   >> /etc/asterisk/extensions_custom.conf
echo '#include "extensions_custom.conf.d/blacklisted_caller.conf"' >> /etc/asterisk/extensions_custom.conf
```

Reload Asterisk dialplan:
```bash
asterisk -rx "dialplan reload"
```

---

## Step 7 — Upload IVR Prompt Files

Record or obtain the voice prompts listed in `ivr/prompts/prompts_list.md`.

Convert to Asterisk-compatible format:
```bash
sox input.wav -r 8000 -c 1 -e signed-integer -b 16 /var/lib/asterisk/sounds/ivr/welcome_greeting.wav
```

---

## Step 8 — Set Up Cron Jobs

```bash
crontab -e
```

Paste the contents of `scripts/cron/crontab.example`, adjusting paths as needed.

---

## Step 9 — Make Shell Scripts Executable

```bash
chmod +x scripts/reports/export_report_email.sh
chmod +x scripts/barring/blacklist_manager.sh
chmod +x scripts/dialer/campaign_launcher.sh
chmod +x scripts/voice_logger/recording_cleanup.sh
```

---

## Step 10 — Test the Setup

### Test report generation:
```bash
python3 scripts/reports/generate_daily_report.py
```

### Test prank detection (dry run):
```bash
python3 scripts/barring/prank_detector.py --dry-run
```

### Test skill router:
```bash
python3 scripts/routing/skill_router.py --menu MAIN_MENU --option 1
```

### Run unit tests:
```bash
python3 -m pytest tests/ -v
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `db.ini not found` | Copy `config/db.example.ini` to `config/db.ini` |
| DB connection refused | Check MySQL is running: `systemctl status mariadb` |
| `ivrs_blacklist` table missing | Run `sql/schema/blacklist_table.sql` |
| Dialplan changes not active | Run `asterisk -rx "dialplan reload"` |
| Recordings not indexed | Check `recording_base_path` in `settings.ini` |
| Cron jobs not running | Check `crontab -l` and `/var/log/vicidial-automation/cron.log` |
