WITH m AS (SELECT COALESCE(MAX(booking_id), 0) AS base FROM public."Booking"),
g AS (SELECT array_agg(guest_id) AS a, count(*) AS cnt FROM public."Guest"),
r AS (SELECT array_agg(room_id) AS a, count(*) AS cnt FROM public."Room"),
s AS (
    SELECT gs,
           (DATE '2026-01-01' + trunc(random() * 365)::int) AS d_in,
           (1 + trunc(random() * 14)::int) AS nights
    FROM generate_series(1, 100000) gs
)
INSERT INTO public."Booking" ("booking_id", "guest_id", "room_id", "check_in_date", "check_out_date")
SELECT
    m.base + s.gs,
    g.a[1 + trunc(random() * g.cnt)::int],
    r.a[1 + trunc(random() * r.cnt)::int],
    s.d_in,
    s.d_in + s.nights
FROM s CROSS JOIN m CROSS JOIN g CROSS JOIN r
WHERE g.cnt > 0 AND r.cnt > 0;

SELECT b.booking_id, g.full_name, r.room_number, b.check_in_date, b.check_out_date
FROM public."Booking" b
JOIN public."Guest" g ON b.guest_id = g.guest_id
JOIN public."Room" r ON b.room_id = r.room_id
WHERE b.check_in_date BETWEEN '2026-01-01' AND '2026-12-31'
  AND g.full_name ILIKE '%Іван%'
ORDER BY b.check_in_date ASC
LIMIT 50;

SELECT r.room_id, r.room_number, rt.type_name, rt.price_per_night
FROM public."Room" r
JOIN public."Room_type" rt ON r.type_id = rt.type_id
WHERE rt.type_name ILIKE '%Люкс%'
  AND CAST(rt.price_per_night AS NUMERIC) BETWEEN 1000 AND 5000
ORDER BY CAST(rt.price_per_night AS NUMERIC) ASC
LIMIT 50;

SELECT
    g.guest_id,
    g.full_name,
    g.email,
    COUNT(b.booking_id) AS total_bookings,
    SUM((b.check_out_date - b.check_in_date) * CAST(rt.price_per_night AS NUMERIC)) AS total_spent
FROM public."Guest" g
JOIN public."Booking" b ON g.guest_id = b.guest_id
JOIN public."Room" r ON b.room_id = r.room_id
JOIN public."Room_type" rt ON r.type_id = rt.type_id
WHERE g.email ILIKE '%@%'
GROUP BY g.guest_id, g.full_name, g.email
HAVING COUNT(b.booking_id) >= 2
ORDER BY total_bookings DESC
LIMIT 50;