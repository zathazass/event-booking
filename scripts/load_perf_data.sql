-- T10.5: 100 events x 1,000 seats, with a realistic mix of seat states.
BEGIN;

INSERT INTO orm_eventmodel (id, name, venue, starts_at, sales_start, sales_end)
SELECT gen_random_uuid(),
       'Perf event ' || e,
       'Perf hall',
       timestamptz '2027-01-01 20:00+05:30' + e * interval '1 day',
       timestamptz '2026-12-01 10:00+05:30',
       timestamptz '2027-01-01 20:00+05:30' + e * interval '1 day'
FROM generate_series(1, 100) AS e;

INSERT INTO orm_categorymodel (event_id, name, price_amount, currency)
SELECT id, 'REGULAR', 1000.00, 'INR'
FROM orm_eventmodel
WHERE name LIKE 'Perf event %';

-- per 10 seats: 1 booked, 1 actively held, 1 held but EXPIRED, 7 free
INSERT INTO orm_seatmodel (event_id, category_id, label, status, owner, expires_at)
SELECT c.event_id,
       c.id,
       'S' || s,
       CASE s % 10 WHEN 0 THEN 'booked' WHEN 1 THEN 'held' WHEN 2 THEN 'held' ELSE 'free' END,
       CASE WHEN s % 10 IN (0, 1, 2) THEN 'perf@example.com' END,
       CASE s % 10 WHEN 1 THEN now() + interval '10 minutes'
                   WHEN 2 THEN now() - interval '1 minute' END
FROM orm_categorymodel c
CROSS JOIN generate_series(1, 1000) AS s
WHERE c.event_id IN (SELECT id FROM orm_eventmodel WHERE name LIKE 'Perf event %');

COMMIT;

ANALYZE;   -- refresh the planner's statistics, or EXPLAIN plans with stale numbers