# Module 2 — Multiskilled Agent Call Routing

## Overview
Routes inbound calls to the best available agent based on a skill matrix, language preference, and customer segment.

## How It Works
1. Caller presses DTMF option in IVR
2. Asterisk dialplan invokes `skill_router.py` via AGI
3. Script queries `ivrs_option_skill_map` → `ivrs_agent_skills` → `vicidial_live_agents`
4. Returns the most appropriate `inbound_group` to route the call

## Skill Dimensions
- **Department**: Billing, Tech Support, Sales, Collections
- **Language**: Hindi, English, Marathi (extensible)
- **Segment**: Premium, Standard

## Files
| File | Purpose |
|------|---------|
| `scripts/routing/skill_router.py` | Core routing logic |
| `sql/schema/skill_matrix_table.sql` | DB schema for skills and agent mapping |
| `ivr/flows/main_menu.conf` | Asterisk dialplan calling the router |

## Adding a New Skill
```sql
INSERT INTO ivrs_skills (skill_code, skill_name, category)
VALUES ('GUJARATI', 'Gujarati Language', 'language');

-- Assign to agent
INSERT INTO ivrs_agent_skills (agent_id, skill_id, skill_level)
VALUES ('1042', (SELECT id FROM ivrs_skills WHERE skill_code='GUJARATI'), 2);
```
