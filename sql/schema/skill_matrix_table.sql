-- ============================================================
-- skill_matrix_table.sql
-- Agent skill mapping for multiskill call routing
-- Run: mysql -u vicidial -p asterisk < sql/schema/skill_matrix_table.sql
-- ============================================================

USE asterisk;

-- ============================================================
-- Skills master table
-- ============================================================

CREATE TABLE IF NOT EXISTS `ivrs_skills` (
  `id`           INT(11)      NOT NULL AUTO_INCREMENT,
  `skill_code`   VARCHAR(50)  NOT NULL COMMENT 'Short code e.g. HINDI, TECH, BILLING',
  `skill_name`   VARCHAR(100) NOT NULL COMMENT 'Display name',
  `category`     VARCHAR(50)  DEFAULT NULL COMMENT 'language | department | segment',
  `is_active`    TINYINT(1)   NOT NULL DEFAULT 1,
  `created_at`   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_skill_code` (`skill_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Skills master list';

-- Seed default skills
INSERT IGNORE INTO `ivrs_skills` (`skill_code`, `skill_name`, `category`) VALUES
  ('HINDI',      'Hindi Language',          'language'),
  ('ENGLISH',    'English Language',        'language'),
  ('MARATHI',    'Marathi Language',        'language'),
  ('BILLING',    'Billing & Payments',      'department'),
  ('TECH',       'Technical Support',       'department'),
  ('SALES',      'Sales & Upsell',          'department'),
  ('COLLECTION', 'Collections & Recovery',  'department'),
  ('PREMIUM',    'Premium Customer Handling','segment'),
  ('STANDARD',   'Standard Support',        'segment');


-- ============================================================
-- Agent skill matrix
-- ============================================================

CREATE TABLE IF NOT EXISTS `ivrs_agent_skills` (
  `id`           INT(11)      NOT NULL AUTO_INCREMENT,
  `agent_id`     VARCHAR(20)  NOT NULL COMMENT 'VICIdial agent user ID',
  `skill_id`     INT(11)      NOT NULL,
  `skill_level`  TINYINT(3)   NOT NULL DEFAULT 1 COMMENT '1=basic, 2=intermediate, 3=expert',
  `is_active`    TINYINT(1)   NOT NULL DEFAULT 1,
  `assigned_by`  VARCHAR(100) DEFAULT 'admin',
  `assigned_at`  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_agent_skill` (`agent_id`, `skill_id`),
  INDEX `idx_agent_id` (`agent_id`),
  INDEX `idx_skill_id` (`skill_id`),
  CONSTRAINT `fk_agent_skill_skill`
    FOREIGN KEY (`skill_id`) REFERENCES `ivrs_skills`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Agent-to-skill mapping';


-- ============================================================
-- IVR option to skill mapping
-- Maps caller IVR selection → required agent skill(s)
-- ============================================================

CREATE TABLE IF NOT EXISTS `ivrs_option_skill_map` (
  `id`            INT(11)      NOT NULL AUTO_INCREMENT,
  `ivr_menu`      VARCHAR(50)  NOT NULL COMMENT 'IVR menu name',
  `dtmf_option`   VARCHAR(5)   NOT NULL COMMENT 'Key pressed by caller (1,2,3 etc)',
  `skill_id`      INT(11)      NOT NULL,
  `priority`      TINYINT(3)   NOT NULL DEFAULT 1 COMMENT 'Lower = higher priority match',
  `inbound_group` VARCHAR(50)  DEFAULT NULL COMMENT 'VICIdial inbound group to route to',
  PRIMARY KEY (`id`),
  INDEX `idx_menu_option` (`ivr_menu`, `dtmf_option`),
  CONSTRAINT `fk_option_skill`
    FOREIGN KEY (`skill_id`) REFERENCES `ivrs_skills`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='IVR option to skill routing map';

-- Seed example routing
INSERT IGNORE INTO `ivrs_option_skill_map` (`ivr_menu`, `dtmf_option`, `skill_id`, `priority`, `inbound_group`) VALUES
  ('MAIN_MENU', '1', (SELECT id FROM ivrs_skills WHERE skill_code='BILLING'),    1, 'INBOUND_BILLING'),
  ('MAIN_MENU', '2', (SELECT id FROM ivrs_skills WHERE skill_code='TECH'),       1, 'INBOUND_TECH'),
  ('MAIN_MENU', '3', (SELECT id FROM ivrs_skills WHERE skill_code='SALES'),      1, 'INBOUND_SALES'),
  ('MAIN_MENU', '4', (SELECT id FROM ivrs_skills WHERE skill_code='COLLECTION'), 1, 'INBOUND_COLLECTIONS');
