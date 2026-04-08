-- ============================================================
-- blacklist_table.sql
-- Creates the prank/spam caller blacklist table
-- Run: mysql -u vicidial -p asterisk < sql/schema/blacklist_table.sql
-- ============================================================

USE asterisk;

CREATE TABLE IF NOT EXISTS `ivrs_blacklist` (
  `id`              INT(11)       NOT NULL AUTO_INCREMENT,
  `phone_number`    VARCHAR(20)   NOT NULL COMMENT 'Caller ANI / CLI number',
  `reason`          VARCHAR(255)  DEFAULT NULL COMMENT 'Reason for barring',
  `status`          ENUM('active','inactive','review') NOT NULL DEFAULT 'active',
  `auto_detected`   TINYINT(1)    NOT NULL DEFAULT 0 COMMENT '1 if auto-flagged by system',
  `call_count`      INT(11)       NOT NULL DEFAULT 0 COMMENT 'Total calls before barring',
  `added_by`        VARCHAR(100)  DEFAULT 'system' COMMENT 'Agent/supervisor who added',
  `created_at`      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `expires_at`      DATETIME      DEFAULT NULL COMMENT 'NULL = permanent bar',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_phone_number` (`phone_number`),
  INDEX `idx_status` (`status`),
  INDEX `idx_phone_status` (`phone_number`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Prank/spam caller blacklist';


-- ============================================================
-- Audit log table for blacklist changes
-- ============================================================

CREATE TABLE IF NOT EXISTS `ivrs_blacklist_audit` (
  `id`           INT(11)      NOT NULL AUTO_INCREMENT,
  `blacklist_id` INT(11)      NOT NULL,
  `action`       ENUM('added','removed','updated','auto_flagged') NOT NULL,
  `performed_by` VARCHAR(100) NOT NULL DEFAULT 'system',
  `old_status`   VARCHAR(20)  DEFAULT NULL,
  `new_status`   VARCHAR(20)  DEFAULT NULL,
  `notes`        TEXT         DEFAULT NULL,
  `action_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  INDEX `idx_blacklist_id` (`blacklist_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Audit trail for blacklist changes';


-- ============================================================
-- Call frequency tracker (used by prank detection logic)
-- ============================================================

CREATE TABLE IF NOT EXISTS `ivrs_call_frequency` (
  `id`             INT(11)     NOT NULL AUTO_INCREMENT,
  `phone_number`   VARCHAR(20) NOT NULL,
  `call_time`      DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `call_duration`  INT(11)     NOT NULL DEFAULT 0 COMMENT 'Call duration in seconds',
  `disposition`    VARCHAR(50) DEFAULT NULL,
  PRIMARY KEY (`id`),
  INDEX `idx_phone_time` (`phone_number`, `call_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Inbound call frequency tracker for prank detection';
