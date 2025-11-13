# Analytics SQL Queries

## 1. Buses with >80% seats booked on a given date
```sql
SELECT
    b.id,
    b.bus_no,
    SUM(bk.seat_count) AS seats_booked,
    b.total_seats,
    SUM(bk.seat_count)::decimal / b.total_seats AS load_factor
FROM reservations_bus AS b
JOIN reservations_booking AS bk ON bk.bus_id = b.id
WHERE
    bk.status = 'active'
    AND bk.travel_date = %(travel_date)s
GROUP BY b.id, b.bus_no, b.total_seats
HAVING SUM(bk.seat_count) > 0.8 * b.total_seats;
```

## 2. Users with more than 10 tickets in the last 30 days
```sql
SELECT
    u.id,
    u.name,
    u.email,
    SUM(bk.seat_count) AS tickets_booked
FROM reservations_user AS u
JOIN reservations_booking AS bk ON bk.user_id = u.id
WHERE
    bk.status = 'active'
    AND bk.travel_date >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY u.id, u.name, u.email
HAVING SUM(bk.seat_count) > 10
ORDER BY tickets_booked DESC;
```

## 3. Top 5 most frequently booked buses in the last 60 days
```sql
SELECT
    b.id,
    b.bus_no,
    COUNT(bk.id) AS booking_count,
    SUM(bk.seat_count) AS seats_booked
FROM reservations_bus AS b
JOIN reservations_booking AS bk ON bk.bus_id = b.id
WHERE
    bk.status = 'active'
    AND bk.travel_date >= CURRENT_DATE - INTERVAL '60 days'
GROUP BY b.id, b.bus_no
ORDER BY seats_booked DESC, booking_count DESC
LIMIT 5;
```

## 4. Buses where reserved seats are underutilized (<30%) in the last 30 days
```sql
WITH booking_stats AS (
    SELECT
        b.id,
        b.bus_no,
        b.reserved_ladies,
        b.reserved_govt,
        COUNT(DISTINCT bk.travel_date) AS service_days,
        SUM(CASE WHEN bk.category = 'ladies' THEN bk.seat_count ELSE 0 END) AS ladies_booked,
        SUM(CASE WHEN bk.category = 'govt' THEN bk.seat_count ELSE 0 END) AS govt_booked
    FROM reservations_bus AS b
    LEFT JOIN reservations_booking AS bk
        ON bk.bus_id = b.id
        AND bk.status = 'active'
        AND bk.travel_date >= CURRENT_DATE - INTERVAL '30 days'
    GROUP BY b.id, b.bus_no, b.reserved_ladies, b.reserved_govt
)
SELECT
    bs.bus_no,
    CASE
        WHEN bs.reserved_ladies > 0 AND bs.service_days > 0
            THEN bs.ladies_booked::decimal / NULLIF(bs.reserved_ladies * bs.service_days, 0)
    END AS ladies_utilization,
    CASE
        WHEN bs.reserved_govt > 0 AND bs.service_days > 0
            THEN bs.govt_booked::decimal / NULLIF(bs.reserved_govt * bs.service_days, 0)
    END AS govt_utilization
FROM booking_stats AS bs
WHERE (
        bs.reserved_ladies > 0
        AND (bs.service_days = 0 OR (bs.ladies_booked::decimal / NULLIF(bs.reserved_ladies * bs.service_days, 0)) < 0.3)
    )
    OR (
        bs.reserved_govt > 0
        AND (bs.service_days = 0 OR (bs.govt_booked::decimal / NULLIF(bs.reserved_govt * bs.service_days, 0)) < 0.3)
    );
```

