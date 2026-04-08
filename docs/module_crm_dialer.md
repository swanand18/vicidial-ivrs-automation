# Module 6 — CRM Revenue Dialer

## Overview
Integrates CRM/lead data with VICIdial's outbound auto-dialer for sales, collections, renewals, and follow-up campaigns.

## Use Cases
| Campaign Type | Example |
|---------------|---------|
| Sales | New product pitch, upsell, cross-sell |
| Collections | EMI reminders, payment recovery |
| Renewals | Subscription, insurance, recharge |
| Follow-up | Post-complaint callback, appointment confirmation |
| Feedback | Post-service survey |

## Files
| File | Purpose |
|------|---------|
| `scripts/dialer/crm_lead_import.py` | Imports CSV leads into VICIdial campaign lists |
| `scripts/dialer/campaign_launcher.sh` | Start/pause campaigns via CLI |
| `sql/reports/revenue_dialer_report.sql` | Campaign performance, disposition, agent conversion |

## Lead Import CSV Format
Required columns: `phone_number, first_name, last_name`
Optional: `city, product, due_amount, priority, comments`

```bash
python3 scripts/dialer/crm_lead_import.py \
    --file /opt/ivrs-reports/leads/pending_leads.csv \
    --campaign EMI_JULY
```

## Campaign Management
```bash
# Start a campaign
./scripts/dialer/campaign_launcher.sh start EMI_JULY

# Pause a campaign
./scripts/dialer/campaign_launcher.sh pause EMI_JULY

# View all campaigns
./scripts/dialer/campaign_launcher.sh list
```

## Dialing Modes (VICIdial native)
| Mode | Use Case |
|------|----------|
| Preview | Agent sees lead before call is placed |
| Auto | System dials, agent receives connected call |
| Predictive | System dials multiple leads per available agent ratio |
| Manual | Agent initiates each call manually |

## Lead Outcome Codes
Configure these in VICIdial campaign statuses:
- `SALE` / `CONVERTED` — Conversion
- `INTERESTED` — Warm lead, follow-up
- `CALLBK` — Scheduled callback
- `NI` — Not interested
- `WN` — Wrong number
- `DNC` — Do not call (added to DNC list)
