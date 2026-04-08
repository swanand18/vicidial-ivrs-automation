-- ============================================================
-- daily_ivr_stats.sql
-- Pull daily IVR call statistics from VICIdial tables
-- Usage: mysql -u vicidial -p asterisk < sql/queries/daily_ivr_stats.sql
--        Or run via Python scripts/reports/generate_daily_report.py
-- ============================================================

USE asterisk;

-- ============================================================
-- 1. Total inbound calls by hour (for the current day)
-- ============================================================

SELECT
    DATE_FORMAT(call_date, '%H:00') AS `hour`,
    COUNT(*)                         AS total_calls,
    SUM(CASE WHEN status = 'ANSWERED' THEN 1 ELSE 0 END)  AS answered,
    SUM(CASE WHEN status = 'ABANDON'  THEN 1 ELSE 0 END)  AS abandoned,
    SUM(CASE WHEN status = 'QUEUETIMEOUT' THEN 1 ELSE 0 END) AS queue_timeout,
    AVG(queue_seconds)               AS avg_wait_sec,
    AVG(talk_sec)                    AS avg_talk_sec
FROM vicidial_closer_log
WHERE DATE(call_date) = CURDATE()
GROUP BY DATE_FORMAT(call_date, '%H:00')
ORDER BY `hour`;


-- ============================================================
-- 2. Daily summary totals
-- ============================================================

SELECT
    DATE(call_date)                                                   AS report_date,
    COUNT(*)                                                          AS total_calls,
    SUM(CASE WHEN status = 'ANSWERED'     THEN 1 ELSE 0 END)         AS calls_answered,
    SUM(CASE WHEN status = 'ABANDON'      THEN 1 ELSE 0 END)         AS calls_abandoned,
    SUM(CASE WHEN status = 'QUEUETIMEOUT' THEN 1 ELSE 0 END)         AS calls_timeout,
    ROUND(AVG(queue_seconds), 0)                                      AS avg_wait_seconds,
    ROUND(AVG(talk_sec), 0)                                           AS avg_handling_seconds,
    MAX(call_date)                                                    AS last_call_time
FROM vicidial_closer_log
WHERE DATE(call_date) = CURDATE();


-- ============================================================
-- 3. Agent performance summary for the day
-- ============================================================

SELECT
    vcl.user                                    AS agent_id,
    vu.full_name                                AS agent_name,
    COUNT(*)                                    AS calls_handled,
    SUM(vcl.talk_sec)                           AS total_talk_seconds,
    ROUND(AVG(vcl.talk_sec), 0)                 AS avg_handling_seconds,
    SUM(vcl.dead_sec)                           AS total_hold_seconds,
    MAX(vcl.call_date)                          AS last_call_time
FROM vicidial_closer_log vcl
LEFT JOIN vicidial_users vu ON vcl.user = vu.user
WHERE DATE(vcl.call_date) = CURDATE()
  AND vcl.status = 'ANSWERED'
GROUP BY vcl.user, vu.full_name
ORDER BY calls_handled DESC;


-- ============================================================
-- 4. Inbound group (queue) distribution
-- ============================================================

SELECT
    in_group                                    AS queue_name,
    COUNT(*)                                    AS total_calls,
    SUM(CASE WHEN status = 'ANSWERED' THEN 1 ELSE 0 END) AS answered,
    SUM(CASE WHEN status = 'ABANDON'  THEN 1 ELSE 0 END) AS abandoned,
    ROUND(AVG(queue_seconds), 0)                AS avg_wait_sec
FROM vicidial_closer_log
WHERE DATE(call_date) = CURDATE()
GROUP BY in_group
ORDER BY total_calls DESC;


-- ============================================================
-- 5. Prank / barred call count for the day
-- ============================================================

SELECT
    COUNT(*)     AS barred_calls_blocked,
    MAX(icf.call_time) AS last_blocked_at
FROM ivrs_call_frequency icf
INNER JOIN ivrs_blacklist bl
    ON icf.phone_number = bl.phone_number
   AND bl.status = 'active'
WHERE DATE(icf.call_time) = CURDATE();
