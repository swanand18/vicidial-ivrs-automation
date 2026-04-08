-- ============================================================
-- prank_detection.sql
-- Identify potential prank / spam callers for barring
-- ============================================================

USE asterisk;

-- ============================================================
-- 1. High-frequency callers (8+ calls in 60 minutes)
-- ============================================================

SELECT
    phone_number,
    COUNT(*)                AS call_count,
    MIN(call_time)          AS first_call,
    MAX(call_time)          AS last_call,
    AVG(call_duration)      AS avg_duration_sec,
    'HIGH_FREQUENCY'        AS flag_reason
FROM ivrs_call_frequency
WHERE call_time >= NOW() - INTERVAL 60 MINUTE
GROUP BY phone_number
HAVING COUNT(*) >= 8
ORDER BY call_count DESC;


-- ============================================================
-- 2. Repeated short-duration calls (5+ calls < 10 seconds)
--    Indicates IVR trolling / hang-ups
-- ============================================================

SELECT
    phone_number,
    COUNT(*)                AS short_call_count,
    MIN(call_time)          AS first_call,
    MAX(call_time)          AS last_call,
    'SHORT_CALL_SPAM'       AS flag_reason
FROM ivrs_call_frequency
WHERE call_time >= NOW() - INTERVAL 60 MINUTE
  AND call_duration < 10
GROUP BY phone_number
HAVING COUNT(*) >= 5
ORDER BY short_call_count DESC;


-- ============================================================
-- 3. Numbers already under review (auto-flagged, pending approval)
-- ============================================================

SELECT
    bl.phone_number,
    bl.reason,
    bl.call_count,
    bl.created_at,
    bl.added_by
FROM ivrs_blacklist bl
WHERE bl.status = 'review'
ORDER BY bl.created_at DESC;


-- ============================================================
-- 4. Combined suspicious list (union of above flags)
-- ============================================================

SELECT phone_number, call_count, flag_reason FROM (
    -- High frequency
    SELECT phone_number, COUNT(*) AS call_count, 'HIGH_FREQUENCY' AS flag_reason
    FROM ivrs_call_frequency
    WHERE call_time >= NOW() - INTERVAL 60 MINUTE
    GROUP BY phone_number
    HAVING COUNT(*) >= 8

    UNION ALL

    -- Short calls
    SELECT phone_number, COUNT(*) AS call_count, 'SHORT_CALL_SPAM' AS flag_reason
    FROM ivrs_call_frequency
    WHERE call_time >= NOW() - INTERVAL 60 MINUTE
      AND call_duration < 10
    GROUP BY phone_number
    HAVING COUNT(*) >= 5
) AS flagged

-- Exclude already active blacklist entries
WHERE phone_number NOT IN (
    SELECT phone_number FROM ivrs_blacklist WHERE status = 'active'
)
ORDER BY call_count DESC;
