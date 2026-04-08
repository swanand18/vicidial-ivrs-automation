-- ============================================================
-- agent_utilization.sql
-- Agent login, talk, pause, wrap-up time report
-- ============================================================

USE asterisk;

-- ============================================================
-- Agent session summary (login/logout + talk time)
-- ============================================================

SELECT
    vl.user                                         AS agent_id,
    vu.full_name                                    AS agent_name,
    MIN(vl.event_time)                              AS first_login,
    MAX(vl.event_time)                              AS last_event,
    SUM(CASE WHEN vl.event = 'AGENTLOGIN'  THEN 1 ELSE 0 END) AS login_count,
    SUM(CASE WHEN vl.event = 'AGENTLOGOUT' THEN 1 ELSE 0 END) AS logout_count,

    -- Talk time from closer log
    COALESCE(cl.total_talk_sec, 0)                  AS total_talk_seconds,
    COALESCE(cl.total_calls, 0)                     AS total_calls_handled,

    -- Pause time
    COALESCE(pa.total_pause_sec, 0)                 AS total_pause_seconds

FROM vicidial_agent_log vl
LEFT JOIN vicidial_users vu
    ON vl.user = vu.user

LEFT JOIN (
    SELECT user,
           COUNT(*)        AS total_calls,
           SUM(talk_sec)   AS total_talk_sec
    FROM vicidial_closer_log
    WHERE DATE(call_date) = CURDATE()
      AND status = 'ANSWERED'
    GROUP BY user
) cl ON vl.user = cl.user

LEFT JOIN (
    SELECT user,
           SUM(pause_sec) AS total_pause_sec
    FROM vicidial_agent_log
    WHERE DATE(event_time) = CURDATE()
      AND event = 'PAUSE'
    GROUP BY user
) pa ON vl.user = pa.user

WHERE DATE(vl.event_time) = CURDATE()
GROUP BY vl.user, vu.full_name, cl.total_talk_sec, cl.total_calls, pa.total_pause_sec
ORDER BY total_calls_handled DESC;


-- ============================================================
-- Occupancy rate calculation
-- Occupancy = Talk Time / (Login Time - Pause Time)
-- ============================================================

SELECT
    agent_id,
    agent_name,
    login_duration_sec,
    pause_sec,
    talk_sec,
    CASE
        WHEN (login_duration_sec - pause_sec) > 0
        THEN ROUND((talk_sec / (login_duration_sec - pause_sec)) * 100, 2)
        ELSE 0
    END AS occupancy_pct
FROM (
    SELECT
        vl.user                                 AS agent_id,
        vu.full_name                            AS agent_name,
        SUM(vl.agent_log_id)                    AS placeholder,
        TIMESTAMPDIFF(SECOND,
            MIN(vl.event_time),
            MAX(vl.event_time))                  AS login_duration_sec,
        COALESCE(pa.total_pause_sec, 0)         AS pause_sec,
        COALESCE(cl.total_talk_sec, 0)          AS talk_sec
    FROM vicidial_agent_log vl
    LEFT JOIN vicidial_users vu ON vl.user = vu.user
    LEFT JOIN (
        SELECT user, SUM(pause_sec) AS total_pause_sec
        FROM vicidial_agent_log
        WHERE DATE(event_time) = CURDATE() AND event = 'PAUSE'
        GROUP BY user
    ) pa ON vl.user = pa.user
    LEFT JOIN (
        SELECT user, SUM(talk_sec) AS total_talk_sec
        FROM vicidial_closer_log
        WHERE DATE(call_date) = CURDATE() AND status = 'ANSWERED'
        GROUP BY user
    ) cl ON vl.user = cl.user
    WHERE DATE(vl.event_time) = CURDATE()
    GROUP BY vl.user, vu.full_name, pa.total_pause_sec, cl.total_talk_sec
) AS utilization_base
ORDER BY occupancy_pct DESC;
