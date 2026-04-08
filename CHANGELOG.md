# Changelog

All notable changes to this project will be documented here.

## [1.0.0] — 2025-07-10

### Added
- Initial release of IVRS Automation System
- Module 1: Automated IVR Daily/Weekly Reporting
- Module 2: Multiskilled Agent Routing Engine
- Module 3: Prank Caller Detection & Barring
- Module 4: Voice Logger with Indexed Search
- Module 5: Business Hour IVR (Pre/Post Work Automation)
- Module 6: CRM-Integrated Outbound Revenue Dialer
- SQL schema for blacklist and skill matrix tables
- Cron job templates for all automation tasks
- Asterisk dialplan configs for IVR flows
- Python unit tests for core logic modules

## [0.9.0] — 2025-06-15

### Added
- Prototype of skill-based routing
- Initial prank detection threshold logic
- Basic cron-based daily report generation

### Fixed
- SQL timezone handling for after-hours IVR
- Recording path indexing bug on AlmaLinux

## [0.8.0] — 2025-05-20

### Added
- Initial VICIdial integration scaffolding
- DB connection config template
- Proof-of-concept outbound dialer lead import
