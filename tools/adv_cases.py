"""Card: Data Modelling Case Studies. Each schema is created and queried in DuckDB at build time."""
from adv_common import *

db = SQL()
S = []

def model(schema, ddl, data):
    """Create the schema's tables (shown) and load sample rows (not shown)."""
    db.setup(f'CREATE SCHEMA {schema}; SET schema = \'{schema}\';')
    db.setup(ddl)
    db.setup(data)
    return pre(ddl)

S.append(('cases-method', 'How to Approach a Modelling Problem', [
 p('Every modelling interview question ("design the database for a cab booking app") is answered the same way. Interviewers want to see the <strong>process</strong> as much as the final tables.'),
 table(['Step', 'What to do'], [
  ['1. Clarify scope', 'Which features? Which users? Scale (rows per day)? Transactions or analytics?'],
  ['2. List entities', 'Nouns in the requirements: rider, driver, trip, payment'],
  ['3. Relationships and cardinality', '1:1, 1:N, M:N; resolve M:N with associative tables'],
  ['4. Keys and constraints', 'Primary, foreign, unique, check; natural vs surrogate keys'],
  ['5. Lifecycle and history', 'Status changes, events, SCD needs, soft deletes, audit'],
  ['6. Access patterns', 'The top queries; indexes, partitioning, denormalisation'],
  ['7. Analytics model', 'Facts at a declared grain, conformed dimensions'],
  ['8. Edge cases', 'Concurrency, money and time zones, privacy, idempotency'],
 ]),
 p('The six case studies below follow these steps. Each OLTP schema was created and loaded with sample rows in DuckDB, and every query result shown is real.'),
]))

# ------------------------------------------------------------------------------------------------ 1. Banking
BANK_DDL = '''
CREATE TABLE customer (customer_id INT PRIMARY KEY, full_name VARCHAR NOT NULL, kyc_status VARCHAR NOT NULL,
                       date_of_birth DATE, created_at TIMESTAMP);
CREATE TABLE account  (account_id INT PRIMARY KEY, account_type VARCHAR CHECK (account_type IN ('SAVINGS','CURRENT','LOAN')),
                       currency CHAR(3) NOT NULL, opened_on DATE, status VARCHAR NOT NULL);
CREATE TABLE account_holder (account_id INT REFERENCES account, customer_id INT REFERENCES customer,
                             role VARCHAR CHECK (role IN ('PRIMARY','JOINT')), PRIMARY KEY (account_id, customer_id));
-- double-entry ledger: every journal entry's postings sum to zero
CREATE TABLE journal_entry (entry_id INT PRIMARY KEY, posted_at TIMESTAMP NOT NULL, description VARCHAR,
                            idempotency_key VARCHAR UNIQUE NOT NULL);       -- retries cannot post twice
CREATE TABLE posting (entry_id INT REFERENCES journal_entry, account_id INT REFERENCES account,
                      amount DECIMAL(18,2) NOT NULL,                        -- + credit, - debit
                      PRIMARY KEY (entry_id, account_id));'''
BANK_DATA = '''
INSERT INTO customer VALUES (1, 'Asha Rao', 'VERIFIED', '1990-04-02', '2025-01-10'), (2, 'Ravi Kumar', 'VERIFIED', '1988-09-15', '2025-02-01');
INSERT INTO account VALUES (1000, 'CURRENT', 'INR', '2025-01-10', 'ACTIVE'), (2000, 'SAVINGS', 'INR', '2025-02-01', 'ACTIVE'),
                           (9000, 'CURRENT', 'INR', '2020-01-01', 'ACTIVE');   -- 9000 = bank cash clearing account
INSERT INTO account_holder VALUES (1000, 1, 'PRIMARY'), (2000, 1, 'JOINT'), (2000, 2, 'PRIMARY');
INSERT INTO journal_entry VALUES (1, '2026-03-01 09:00', 'Salary deposit', 'pay-001'),
                                 (2, '2026-03-02 12:30', 'Transfer to savings', 'trf-777'),
                                 (3, '2026-03-03 18:10', 'ATM withdrawal', 'atm-555');
INSERT INTO posting VALUES (1, 1000,  50000), (1, 9000, -50000),
                           (2, 1000, -20000), (2, 2000,  20000),
                           (3, 1000,  -5000), (3, 9000,   5000);'''
S.append(('case-banking', 'Banking System', [
 p('<strong>Scope:</strong> customers with KYC, accounts (savings, current, loan), joint accounts, deposits, transfers and withdrawals, statements. <strong>Non-negotiables:</strong> money is never created or lost, every change is auditable, retries never post twice.'),
 h3('Key design decisions'),
 ul(['<strong>Double-entry ledger</strong>: each money movement is a journal entry with postings that sum to zero (debit one account, credit another). Balances are derived from postings, so they can always be proven',
     '<strong>Joint accounts</strong>: customer and account are M:N, resolved by <code>account_holder</code> with a role',
     '<strong>Idempotency key</strong> on each entry: a payment retried after a timeout is rejected by the UNIQUE constraint instead of debiting twice',
     '<strong>DECIMAL for money</strong>, never floating point; currency stored with the account',
     '<strong>Immutability</strong>: postings are never updated; corrections are reversing entries']),
 model('bank', BANK_DDL, BANK_DATA),
 h3('Every entry must balance, and balances are derived'),
 db.q('''SELECT entry_id, SUM(amount) AS must_be_zero FROM posting GROUP BY entry_id ORDER BY entry_id;'''),
 db.q('''-- WRONG: holders joined before summing
SELECT a.account_id, a.account_type, SUM(p.amount) AS balance,
       STRING_AGG(c.full_name || ' (' || h.role || ')', ', ' ORDER BY h.role DESC) AS holders
FROM account a
JOIN posting p USING (account_id)
JOIN account_holder h USING (account_id)
JOIN customer c USING (customer_id)
WHERE a.account_id <> 9000
GROUP BY a.account_id, a.account_type ORDER BY a.account_id;'''),
 note('This version is <strong>wrong</strong>: joint account 2000 has two holders, so its single 20,000 posting is counted twice (40,000), and Asha is listed once per posting on account 1000. It is the same fan-out problem as joining two fact tables. Aggregate the postings first, then attach the holders:'),
 db.q('''-- RIGHT: sum postings per account first, then attach holders
WITH bal AS (SELECT account_id, SUM(amount) AS balance FROM posting GROUP BY account_id)
SELECT b.account_id, b.balance,
       (SELECT STRING_AGG(c.full_name, ', ') FROM account_holder h JOIN customer c USING (customer_id)
        WHERE h.account_id = b.account_id) AS holders
FROM bal b WHERE b.account_id <> 9000 ORDER BY b.account_id;'''),
 h3('Analytics model'),
 table(['Table', 'Type and grain'], [
  ['fact_transaction', 'Transaction fact: one row per posting (account, date, channel, amount)'],
  ['fact_daily_balance', 'Periodic snapshot: one row per account per day (semi-additive balance)'],
  ['dim_customer', 'SCD2 (segment, KYC status, address over time)'],
  ['dim_account, dim_date, dim_channel, dim_branch', 'Conformed dimensions'],
 ]),
 say('"For banking I use a double-entry ledger: journal entries whose postings sum to zero, balances derived from postings, immutable rows with reversing entries for corrections, DECIMAL money, and an idempotency key so retries never post twice. Joint accounts are M:N through account_holder. Analytics uses a transaction fact plus a daily balance snapshot, with SCD2 customers."'),
]))

# ------------------------------------------------------------------------------------------------ 2. Cab booking
CAB_DDL = '''
CREATE TABLE rider  (rider_id INT PRIMARY KEY, name VARCHAR, phone VARCHAR UNIQUE, rating DECIMAL(3,2));
CREATE TABLE driver (driver_id INT PRIMARY KEY, name VARCHAR, licence_no VARCHAR UNIQUE, rating DECIMAL(3,2));
CREATE TABLE vehicle (vehicle_id INT PRIMARY KEY, driver_id INT REFERENCES driver, category VARCHAR, plate VARCHAR UNIQUE);
CREATE TABLE zone (zone_id INT PRIMARY KEY, city VARCHAR, name VARCHAR);
CREATE TABLE trip (trip_id INT PRIMARY KEY, rider_id INT REFERENCES rider, driver_id INT REFERENCES driver,
                   pickup_zone INT REFERENCES zone, drop_zone INT REFERENCES zone,
                   status VARCHAR CHECK (status IN ('REQUESTED','ACCEPTED','STARTED','COMPLETED','CANCELLED')),
                   requested_at TIMESTAMP, accepted_at TIMESTAMP, started_at TIMESTAMP, completed_at TIMESTAMP,
                   surge_multiplier DECIMAL(3,2) DEFAULT 1.0, fare DECIMAL(10,2), distance_km DECIMAL(6,2));
CREATE TABLE trip_event (trip_id INT REFERENCES trip, event_time TIMESTAMP, status VARCHAR,   -- full status history
                         lat DECIMAL(9,6), lon DECIMAL(9,6));
CREATE TABLE payment (payment_id INT PRIMARY KEY, trip_id INT REFERENCES trip UNIQUE, method VARCHAR, amount DECIMAL(10,2), status VARCHAR);'''
CAB_DATA = '''
INSERT INTO rider VALUES (1, 'Asha', '+91-1', 4.9), (2, 'Ravi', '+91-2', 4.6);
INSERT INTO driver VALUES (10, 'Kiran', 'DL-1', 4.8), (11, 'Leela', 'DL-2', 4.7);
INSERT INTO vehicle VALUES (100, 10, 'SEDAN', 'MH12AB1'), (101, 11, 'MINI', 'MH12AB2');
INSERT INTO zone VALUES (1, 'Pune', 'Airport'), (2, 'Pune', 'Hinjewadi'), (3, 'Pune', 'Koregaon Park');
INSERT INTO trip VALUES
 (1, 1, 10, 1, 2, 'COMPLETED', '2026-03-01 08:00', '2026-03-01 08:01', '2026-03-01 08:09', '2026-03-01 08:45', 1.5, 540, 21.0),
 (2, 2, 11, 2, 3, 'COMPLETED', '2026-03-01 09:10', '2026-03-01 09:12', '2026-03-01 09:20', '2026-03-01 09:50', 1.0, 310, 14.5),
 (3, 1, 10, 3, 1, 'CANCELLED', '2026-03-01 19:00', '2026-03-01 19:02', NULL, NULL, 1.2, NULL, NULL),
 (4, 2, NULL, 1, 3, 'CANCELLED', '2026-03-01 23:30', NULL, NULL, NULL, 1.0, NULL, NULL),
 (5, 1, 11, 1, 2, 'COMPLETED', '2026-03-02 07:50', '2026-03-02 07:55', '2026-03-02 08:06', '2026-03-02 08:40', 1.3, 470, 20.5);
INSERT INTO payment VALUES (1, 1, 'UPI', 540, 'PAID'), (2, 2, 'CARD', 310, 'PAID'), (3, 5, 'UPI', 470, 'PAID');'''
S.append(('case-cab', 'Cab Booking Platform', [
 p('<strong>Scope:</strong> riders request trips, drivers accept, trips move through statuses, fares include surge pricing, payments and ratings. <strong>Scale:</strong> millions of trips a day and GPS pings every few seconds, which do not belong in the OLTP database.'),
 h3('Key design decisions'),
 ul(['<strong>Trip lifecycle</strong>: the current status and milestone timestamps live on <code>trip</code>; every transition is also appended to <code>trip_event</code> for audit and analytics',
     '<strong>GPS pings</strong> go to a stream (Kafka) and a time-series or lake store, not the OLTP database; only pickup, drop and route summary are kept on the trip',
     '<strong>Surge multiplier and fare</strong> are stored on the trip at booking time, never recomputed from current pricing',
     '<strong>One payment per trip</strong> (UNIQUE trip_id); refunds as separate records',
     '<strong>Zones</strong> as a dimension (often H3 hexagons) for pricing and supply-demand analytics']),
 model('cab', CAB_DDL, CAB_DATA),
 h3('Operational metrics'),
 db.q('''SELECT z.name AS pickup_zone,
       COUNT(*)                                                          AS requests,
       COUNT(*) FILTER (WHERE status = 'COMPLETED')                      AS completed,
       ROUND(100.0 * COUNT(*) FILTER (WHERE status = 'CANCELLED') / COUNT(*), 1) AS cancel_pct,
       ROUND(AVG(DATE_DIFF('minute', requested_at, started_at)), 1)      AS avg_wait_min,
       ROUND(AVG(fare / distance_km), 1)                                 AS fare_per_km
FROM trip t JOIN zone z ON z.zone_id = t.pickup_zone
GROUP BY z.name ORDER BY requests DESC;'''),
 db.q('''SELECT d.name AS driver,
       COUNT(*) FILTER (WHERE t.status = 'COMPLETED')      AS trips,
       SUM(t.fare)                                          AS earnings,
       ROUND(SUM(t.distance_km), 1)                         AS km
FROM driver d LEFT JOIN trip t ON t.driver_id = d.driver_id
GROUP BY d.name ORDER BY earnings DESC;'''),
 h3('Analytics model'),
 table(['Table', 'Type and grain'], [
  ['fact_trip', '<strong>Accumulating snapshot</strong>: one row per trip with requested, accepted, started, completed timestamps and durations between them'],
  ['fact_trip_event', 'Transaction fact: one row per status change'],
  ['fact_driver_hour', 'Periodic snapshot: online minutes, trips, earnings per driver per hour'],
  ['dim_rider, dim_driver (SCD2), dim_vehicle, dim_zone, dim_date, dim_time', 'Dimensions; dim_zone plays pickup and drop roles'],
 ]),
 say('"A trip has a status lifecycle, so I keep current status and milestone timestamps on the trip and append every transition to a trip_event table. Fares and surge are frozen at booking. GPS pings go to a stream and the lake, not the OLTP database. For analytics, fact_trip is an accumulating snapshot, zone is a role-playing dimension for pickup and drop, and I add an hourly driver snapshot for supply metrics."'),
]))

# ------------------------------------------------------------------------------------------------ 3. E-commerce
SHOP_DDL = '''
CREATE TABLE customer (customer_id INT PRIMARY KEY, email VARCHAR UNIQUE NOT NULL, created_at TIMESTAMP);
CREATE TABLE category (category_id INT PRIMARY KEY, name VARCHAR, parent_id INT);   -- tree: parent_id -> category_id
CREATE TABLE product  (product_id INT PRIMARY KEY, name VARCHAR, category_id INT REFERENCES category, brand VARCHAR);
CREATE TABLE sku      (sku_id INT PRIMARY KEY, product_id INT REFERENCES product, size VARCHAR, colour VARCHAR,
                       list_price DECIMAL(10,2) NOT NULL);                                            -- sellable variant
CREATE TABLE inventory (sku_id INT REFERENCES sku, warehouse VARCHAR, on_hand INT CHECK (on_hand >= 0),
                        PRIMARY KEY (sku_id, warehouse));
CREATE TABLE orders   (order_id INT PRIMARY KEY, customer_id INT REFERENCES customer, ordered_at TIMESTAMP,
                       status VARCHAR, shipping_address VARCHAR);                    -- address copied at order time
CREATE TABLE order_item (order_id INT REFERENCES orders, line_no INT, sku_id INT REFERENCES sku, qty INT CHECK (qty > 0),
                         unit_price DECIMAL(10,2) NOT NULL, discount DECIMAL(10,2) DEFAULT 0,   -- price charged
                         PRIMARY KEY (order_id, line_no));
CREATE TABLE return_item (order_id INT, line_no INT, returned_qty INT, reason VARCHAR, refunded DECIMAL(10,2),
                          FOREIGN KEY (order_id, line_no) REFERENCES order_item (order_id, line_no));'''
SHOP_DATA = '''
INSERT INTO customer VALUES (1, 'asha@mail.com', '2025-06-01'), (2, 'ravi@mail.com', '2025-07-01');
INSERT INTO category VALUES (1, 'Fashion', NULL), (2, 'Men', 1), (3, 'Women', 1), (4, 'Electronics', NULL);
INSERT INTO product VALUES (10, 'Linen Shirt', 2, 'Weave'), (11, 'Summer Dress', 3, 'Bloom'), (12, 'Earbuds', 4, 'Sonix');
INSERT INTO sku VALUES (100, 10, 'M', 'white', 1200), (101, 10, 'L', 'white', 1200), (102, 11, 'S', 'red', 2500), (103, 12, NULL, 'black', 3000);
INSERT INTO inventory VALUES (100, 'PUN', 40), (101, 'PUN', 0), (102, 'BLR', 12), (103, 'PUN', 25);
INSERT INTO orders VALUES (5001, 1, '2026-03-01 10:00', 'DELIVERED', 'Pune'), (5002, 2, '2026-03-02 11:00', 'DELIVERED', 'Delhi'),
                          (5003, 1, '2026-03-05 20:00', 'SHIPPED', 'Pune');
INSERT INTO order_item VALUES (5001, 1, 100, 2, 1100, 0), (5001, 2, 103, 1, 2800, 200),
                              (5002, 1, 102, 1, 2500, 0), (5003, 1, 101, 1, 1200, 0);
INSERT INTO return_item VALUES (5001, 1, 1, 'size', 1100);'''
S.append(('case-ecommerce', 'E-commerce Platform', [
 p('<strong>Scope:</strong> catalogue with variants, inventory per warehouse, carts, orders, payments, shipments, returns and reviews. <strong>Traps:</strong> prices change, addresses change, products have variants, returns are partial.'),
 h3('Key design decisions'),
 ul(['<strong>Product vs SKU</strong>: a product ("Linen Shirt") has sellable variants (size M white) with their own price and stock',
     '<strong>Snapshot values at order time</strong>: unit price, discount and shipping address are copied onto the order, so history never changes when the catalogue does',
     '<strong>Category tree</strong> via a self-referencing parent_id (query with a recursive CTE)',
     '<strong>Inventory per SKU per warehouse</strong> with a non-negative check; reservations decrement stock atomically',
     '<strong>Returns at line level</strong> with quantity and refund amount, so partial returns are exact']),
 model('shop', SHOP_DDL, SHOP_DATA),
 h3('Net revenue by top-level category, after returns'),
 db.q('''WITH RECURSIVE tree AS (
  SELECT category_id, name AS top_category FROM category WHERE parent_id IS NULL
  UNION ALL
  SELECT c.category_id, t.top_category FROM category c JOIN tree t ON c.parent_id = t.category_id
),
lines AS (
  SELECT oi.order_id, oi.line_no, p.category_id,
         oi.qty * oi.unit_price - oi.discount AS gross,
         COALESCE(r.refunded, 0)               AS refunded
  FROM order_item oi
  JOIN sku s USING (sku_id) JOIN product p USING (product_id)
  LEFT JOIN return_item r USING (order_id, line_no)
)
SELECT t.top_category, SUM(gross) AS gross, SUM(refunded) AS refunds, SUM(gross - refunded) AS net
FROM lines l JOIN tree t USING (category_id)
GROUP BY t.top_category ORDER BY net DESC;'''),
 db.q('''SELECT s.sku_id, p.name, s.size, SUM(i.on_hand) AS on_hand,
       CASE WHEN SUM(i.on_hand) = 0 THEN 'OUT OF STOCK' ELSE 'available' END AS status
FROM sku s JOIN product p USING (product_id) JOIN inventory i USING (sku_id)
GROUP BY s.sku_id, p.name, s.size ORDER BY s.sku_id;'''),
 h3('Analytics model'),
 table(['Table', 'Type and grain'], [
  ['fact_order_line', 'One row per order line: qty, gross, discount, tax, net'],
  ['fact_return_line', 'One row per returned line (combine with sales via drill-across, not a direct join)'],
  ['fact_inventory_daily', 'Periodic snapshot per SKU per warehouse per day'],
  ['fact_web_session', 'Funnel: views, add-to-cart, checkout, purchase'],
  ['dim_product (SCD2 on category, brand), dim_customer, dim_date, dim_warehouse, dim_promotion', 'Dimensions'],
 ]),
 say('"I separate product from SKU, keep inventory per SKU per warehouse, model categories as a tree, and snapshot price, discount and address on the order line so history never changes. Returns are line-level for partial refunds. Analytics has an order-line fact, a return fact combined by drill-across, a daily inventory snapshot and a web funnel fact."'),
]))

# ------------------------------------------------------------------------------------------------ 4. Video streaming
VOD_DDL = '''
CREATE TABLE account (account_id INT PRIMARY KEY, email VARCHAR UNIQUE, country CHAR(2), created_at DATE);
CREATE TABLE plan (plan_id INT PRIMARY KEY, name VARCHAR, max_streams INT, monthly_price DECIMAL(8,2));
CREATE TABLE subscription (account_id INT REFERENCES account, plan_id INT REFERENCES plan,
                           valid_from DATE, valid_to DATE, PRIMARY KEY (account_id, valid_from));   -- plan history
CREATE TABLE profile (profile_id INT PRIMARY KEY, account_id INT REFERENCES account, name VARCHAR, is_kids BOOLEAN);
CREATE TABLE title (title_id INT PRIMARY KEY, name VARCHAR, title_type VARCHAR CHECK (title_type IN ('MOVIE','SERIES')),
                    release_year INT, maturity_rating VARCHAR);
CREATE TABLE episode (episode_id INT PRIMARY KEY, title_id INT REFERENCES title, season INT, episode_no INT, runtime_min INT);
CREATE TABLE genre (genre_id INT PRIMARY KEY, name VARCHAR);
CREATE TABLE title_genre (title_id INT REFERENCES title, genre_id INT REFERENCES genre, PRIMARY KEY (title_id, genre_id));
-- high-volume events: in production these stream to Kafka and the lakehouse, partitioned by date
CREATE TABLE playback_session (session_id VARCHAR PRIMARY KEY, profile_id INT REFERENCES profile,
                               episode_id INT REFERENCES episode, device VARCHAR,
                               started_at TIMESTAMP, watched_min INT);'''
VOD_DATA = '''
INSERT INTO account VALUES (1, 'a@mail.com', 'IN', '2025-01-01'), (2, 'b@mail.com', 'IN', '2025-05-01');
INSERT INTO plan VALUES (1, 'Mobile', 1, 149), (2, 'Premium', 4, 649);
INSERT INTO subscription VALUES (1, 1, '2025-01-01', '2025-12-31'), (1, 2, '2026-01-01', NULL), (2, 1, '2025-05-01', NULL);
INSERT INTO profile VALUES (11, 1, 'Asha', false), (12, 1, 'Kids', true), (21, 2, 'Ravi', false);
INSERT INTO title VALUES (500, 'Data Heist', 'SERIES', 2025, '16+'), (501, 'Ocean Tales', 'SERIES', 2024, 'U'), (502, 'The Pipeline', 'MOVIE', 2026, '13+');
INSERT INTO episode VALUES (5001, 500, 1, 1, 50), (5002, 500, 1, 2, 48), (5003, 500, 1, 3, 52), (5011, 501, 1, 1, 25), (5021, 502, 1, 1, 118);
INSERT INTO genre VALUES (1, 'Thriller'), (2, 'Kids'), (3, 'Documentary'), (4, 'Drama');
INSERT INTO title_genre VALUES (500, 1), (500, 4), (501, 2), (501, 3), (502, 4);
INSERT INTO playback_session VALUES
 ('s1', 11, 5001, 'TV', '2026-03-01 21:00', 50), ('s2', 11, 5002, 'TV', '2026-03-01 21:52', 48),
 ('s3', 11, 5003, 'TV', '2026-03-01 22:42', 30), ('s4', 12, 5011, 'TABLET', '2026-03-02 17:00', 25),
 ('s5', 21, 5021, 'MOBILE', '2026-03-02 22:00', 40), ('s6', 21, 5001, 'MOBILE', '2026-03-03 08:10', 12);'''
S.append(('case-streaming', 'Video Streaming Service', [
 p('<strong>Scope:</strong> accounts with subscription plans, several profiles per account, a catalogue of movies and series with seasons and episodes, genres, and playback. <strong>Scale:</strong> playback emits heartbeat events every few seconds for millions of concurrent streams, so viewing data is modelled for the lakehouse, not the OLTP database.'),
 h3('Key design decisions'),
 ul(['<strong>Account vs profile</strong>: billing belongs to the account, viewing and recommendations to the profile',
     '<strong>Subscription history</strong> with validity dates, so revenue and churn can be computed for any month',
     '<strong>Title → episode</strong> hierarchy; a movie is a title with one playable item, which keeps playback uniform',
     '<strong>Genres are M:N</strong> through title_genre',
     '<strong>Playback</strong>: raw heartbeats stream to Kafka and the lake; a sessionisation job aggregates them into one row per playback session']),
 model('vod', VOD_DDL, VOD_DATA),
 h3('Completion rate per title, and binge sessions'),
 db.q('''SELECT t.name, COUNT(*) AS plays, SUM(ps.watched_min) AS minutes,
       ROUND(100.0 * AVG(LEAST(ps.watched_min::DOUBLE / e.runtime_min, 1)), 1) AS avg_completion_pct
FROM playback_session ps
JOIN episode e USING (episode_id) JOIN title t USING (title_id)
GROUP BY t.name ORDER BY minutes DESC;'''),
 db.q('''-- a binge: consecutive episodes of one series within 15 minutes of the previous one ending
WITH s AS (
  SELECT p.name AS profile, t.name AS title, ps.started_at, ps.watched_min,
         LAG(ps.started_at + INTERVAL (ps.watched_min) MINUTE)
           OVER (PARTITION BY ps.profile_id, e.title_id ORDER BY ps.started_at) AS prev_end
  FROM playback_session ps JOIN episode e USING (episode_id) JOIN title t USING (title_id)
  JOIN profile p USING (profile_id)
)
SELECT profile, title, COUNT(*) + 1 AS episodes_in_a_row
FROM s
WHERE started_at - prev_end <= INTERVAL 15 MINUTE
GROUP BY profile, title;'''),
 h3('Analytics model'),
 table(['Table', 'Type and grain'], [
  ['fact_playback_session', 'One row per session: profile, episode, device, minutes, completion'],
  ['fact_subscription_month', 'Periodic snapshot: one row per account per month (plan, MRR, churn flag)'],
  ['fact_title_daily', 'Aggregate: views and minutes per title per country per day'],
  ['dim_title (with bridge to genres), dim_profile, dim_device, dim_date, dim_country', 'Dimensions; genre is multi-valued, handled with a bridge table'],
 ]),
 say('"I split account (billing) from profile (viewing), keep subscription history with validity dates for revenue and churn, model title to episode as a hierarchy and genres as M:N. Playback heartbeats are too voluminous for OLTP, so they stream to the lakehouse and are sessionised into a playback-session fact, used for completion rates, binge analysis and recommendations."'),
]))

# ------------------------------------------------------------------------------------------------ 5. Learning platform
LMS_DDL = '''
CREATE TABLE learner (learner_id INT PRIMARY KEY, name VARCHAR, email VARCHAR UNIQUE, experience_years INT);
CREATE TABLE mentor  (mentor_id INT PRIMARY KEY, name VARCHAR, company VARCHAR, max_learners INT);
CREATE TABLE program (program_id INT PRIMARY KEY, name VARCHAR, version INT);              -- versioned curriculum
CREATE TABLE module  (module_id INT PRIMARY KEY, program_id INT REFERENCES program, seq INT, name VARCHAR);
CREATE TABLE lesson  (lesson_id INT PRIMARY KEY, module_id INT REFERENCES module, seq INT, name VARCHAR, kind VARCHAR);
CREATE TABLE cohort  (cohort_id INT PRIMARY KEY, program_id INT REFERENCES program, start_date DATE);
CREATE TABLE enrolment (learner_id INT REFERENCES learner, cohort_id INT REFERENCES cohort, mentor_id INT REFERENCES mentor,
                        status VARCHAR CHECK (status IN ('ACTIVE','PAUSED','COMPLETED','DROPPED')),
                        enrolled_on DATE, PRIMARY KEY (learner_id, cohort_id));
CREATE TABLE lesson_progress (learner_id INT, lesson_id INT REFERENCES lesson, completed_at TIMESTAMP,
                              score INT, PRIMARY KEY (learner_id, lesson_id));
CREATE TABLE mock_interview (interview_id INT PRIMARY KEY, learner_id INT, mentor_id INT, held_on DATE,
                             topic VARCHAR, rating INT CHECK (rating BETWEEN 1 AND 5));'''
LMS_DATA = '''
INSERT INTO learner VALUES (1, 'Asha', 'asha@mail.com', 2), (2, 'Ravi', 'ravi@mail.com', 5), (3, 'Meera', 'meera@mail.com', 1);
INSERT INTO mentor VALUES (1, 'Arjun', 'Fintech Co', 3), (2, 'Pooja', 'Retail Co', 3);
INSERT INTO program VALUES (1, 'Advanced Data Engineering', 2);
INSERT INTO module VALUES (1, 1, 1, 'Programming'), (2, 1, 2, 'Fundamentals'), (3, 1, 3, 'Tools');
INSERT INTO lesson VALUES (101, 1, 1, 'Joins', 'VIDEO'), (102, 1, 2, 'Windows', 'VIDEO'), (103, 1, 3, 'SQL test', 'ASSESSMENT'),
                          (201, 2, 1, 'ACID', 'VIDEO'), (202, 2, 2, 'SCDs', 'VIDEO'), (301, 3, 1, 'Spark', 'VIDEO');
INSERT INTO cohort VALUES (10, 1, '2026-01-05');
INSERT INTO enrolment VALUES (1, 10, 1, 'ACTIVE', '2026-01-02'), (2, 10, 1, 'ACTIVE', '2026-01-03'), (3, 10, 2, 'PAUSED', '2026-01-04');
INSERT INTO lesson_progress VALUES (1, 101, '2026-01-06', NULL), (1, 102, '2026-01-08', NULL), (1, 103, '2026-01-10', 82),
  (1, 201, '2026-01-15', NULL), (2, 101, '2026-01-07', NULL), (2, 102, '2026-01-09', NULL), (2, 103, '2026-01-12', 64),
  (2, 201, '2026-01-20', NULL), (2, 202, '2026-01-22', NULL), (2, 301, '2026-01-29', NULL), (3, 101, '2026-01-08', NULL);
INSERT INTO mock_interview VALUES (1, 1, 1, '2026-02-01', 'SQL', 4), (2, 2, 1, '2026-02-03', 'SQL', 3), (3, 2, 1, '2026-02-10', 'Spark', 5);'''
S.append(('case-learning', 'Online Learning Platform', [
 p('<strong>Scope:</strong> an upskilling platform with a structured program (modules and lessons), cohorts, mentors, progress tracking, assessments and mock interviews. <strong>Questions the business asks:</strong> where do learners drop off, which mentors are overloaded, how do assessment scores relate to interview performance?'),
 h3('Key design decisions'),
 ul(['<strong>Program → module → lesson</strong> hierarchy with sequence numbers, and a <strong>program version</strong>, because the curriculum changes over time',
     '<strong>Cohort</strong> (a batch starting on a date) between learner and program, so the same program can run many times',
     '<strong>Enrolment</strong> carries the mentor and a status lifecycle (active, paused, completed, dropped)',
     '<strong>lesson_progress</strong> with a composite key: one completion per learner per lesson, with an optional score',
     '<strong>Mentor capacity</strong> stored so assignments can be checked against it']),
 model('lms', LMS_DDL, LMS_DATA),
 h3('Progress funnel by module'),
 db.q('''SELECT m.seq, m.name AS module,
       COUNT(DISTINCT lp.learner_id)                                      AS learners_started,
       ROUND(100.0 * COUNT(lp.lesson_id) /
             (COUNT(DISTINCT l.lesson_id) * (SELECT COUNT(*) FROM enrolment)), 1) AS completion_pct
FROM module m
JOIN lesson l USING (module_id)
LEFT JOIN lesson_progress lp USING (lesson_id)
GROUP BY m.seq, m.name ORDER BY m.seq;'''),
 db.q('''SELECT me.name AS mentor, me.max_learners,
       COUNT(DISTINCT e.learner_id)                 AS assigned,   -- DISTINCT: mocks multiply rows
       ROUND(AVG(mi.rating), 1)                     AS avg_mock_rating,
       COUNT(mi.interview_id)                       AS mocks_held
FROM mentor me
LEFT JOIN enrolment e ON e.mentor_id = me.mentor_id
LEFT JOIN mock_interview mi ON mi.mentor_id = me.mentor_id AND mi.learner_id = e.learner_id
GROUP BY me.name, me.max_learners ORDER BY me.name;'''),
 h3('Analytics model'),
 table(['Table', 'Type and grain'], [
  ['fact_lesson_completion', 'One row per learner per lesson completed (with score)'],
  ['fact_learner_week', 'Periodic snapshot: progress %, active days, status per learner per week'],
  ['fact_mock_interview', 'One row per mock interview with rating'],
  ['dim_learner, dim_mentor, dim_lesson (with module and program version), dim_cohort, dim_date', 'Dimensions'],
 ]),
 say('"I model program, module and lesson as a versioned hierarchy, cohorts as runs of a program, and enrolment as the learner-cohort link carrying mentor and status. Progress is one row per learner per lesson. Analytics uses a completion fact and a weekly learner snapshot to find drop-off points and correlate assessment scores with mock interview ratings."'),
]))

# ------------------------------------------------------------------------------------------------ 6. Hospital network
HOSP_DDL = '''
CREATE TABLE hospital (hospital_id INT PRIMARY KEY, name VARCHAR, city VARCHAR);
CREATE TABLE department (dept_id INT PRIMARY KEY, hospital_id INT REFERENCES hospital, name VARCHAR);
CREATE TABLE doctor (doctor_id INT PRIMARY KEY, name VARCHAR, specialty VARCHAR, dept_id INT REFERENCES department);
CREATE TABLE patient (patient_id INT PRIMARY KEY, mrn VARCHAR UNIQUE,            -- medical record number
                      full_name VARCHAR, date_of_birth DATE, phone VARCHAR);      -- PHI: restricted access
CREATE TABLE bed (bed_id INT PRIMARY KEY, dept_id INT REFERENCES department, ward VARCHAR, bed_type VARCHAR);
CREATE TABLE appointment (appointment_id INT PRIMARY KEY, patient_id INT REFERENCES patient, doctor_id INT REFERENCES doctor,
                          scheduled_at TIMESTAMP, status VARCHAR CHECK (status IN ('BOOKED','COMPLETED','NO_SHOW','CANCELLED')));
CREATE TABLE admission (admission_id INT PRIMARY KEY, patient_id INT REFERENCES patient, hospital_id INT REFERENCES hospital,
                        bed_id INT REFERENCES bed, attending_doctor INT REFERENCES doctor,
                        admitted_at TIMESTAMP NOT NULL, discharged_at TIMESTAMP, discharge_type VARCHAR);
CREATE TABLE diagnosis (admission_id INT REFERENCES admission, icd10_code VARCHAR, is_primary BOOLEAN,
                        PRIMARY KEY (admission_id, icd10_code));
CREATE TABLE bill (bill_id INT PRIMARY KEY, admission_id INT REFERENCES admission, total DECIMAL(12,2),
                   insurer VARCHAR, claim_status VARCHAR);'''
HOSP_DATA = '''
INSERT INTO hospital VALUES (1, 'City Hospital North', 'Pune'), (2, 'City Hospital South', 'Pune');
INSERT INTO department VALUES (10, 1, 'Cardiology'), (11, 1, 'General Medicine'), (20, 2, 'Orthopaedics');
INSERT INTO doctor VALUES (100, 'Dr Mehta', 'Cardiology', 10), (101, 'Dr Iyer', 'Internal Medicine', 11), (200, 'Dr Shah', 'Orthopaedics', 20);
INSERT INTO patient VALUES (1, 'MRN-0001', 'Asha Rao', '1958-02-11', '+91-1'), (2, 'MRN-0002', 'Ravi Kumar', '1975-07-30', '+91-2'),
                           (3, 'MRN-0003', 'Meera Nair', '1990-12-01', '+91-3');
INSERT INTO bed VALUES (1, 10, 'C1', 'ICU'), (2, 10, 'C1', 'GENERAL'), (3, 11, 'M1', 'GENERAL'), (4, 20, 'O1', 'GENERAL');
INSERT INTO admission VALUES
 (1, 1, 1, 1, 100, '2026-02-01 10:00', '2026-02-06 12:00', 'HOME'),
 (2, 1, 1, 2, 100, '2026-02-20 08:00', '2026-02-24 11:00', 'HOME'),       -- readmitted 14 days later
 (3, 2, 2, 4, 200, '2026-02-10 09:00', '2026-02-12 10:00', 'HOME'),
 (4, 3, 1, 3, 101, '2026-03-01 22:00', NULL, NULL);                        -- still admitted
INSERT INTO diagnosis VALUES (1, 'I21.4', true), (2, 'I50.9', true), (3, 'S82.2', true), (4, 'J18.9', true);
INSERT INTO bill VALUES (1, 1, 185000, 'HealthSure', 'PAID'), (2, 2, 96000, 'HealthSure', 'SUBMITTED'), (3, 3, 120000, NULL, 'SELF_PAY');
INSERT INTO appointment VALUES (1, 2, 200, '2026-03-02 10:00', 'COMPLETED'), (2, 1, 100, '2026-03-03 11:00', 'NO_SHOW');'''
S.append(('case-hospital', 'Hospital Network', [
 p('<strong>Scope:</strong> several hospitals with departments, doctors, patients, appointments, admissions with beds, diagnoses coded in ICD-10, billing and insurance claims. <strong>Constraints:</strong> patient data is highly sensitive health information, regulated by laws such as India\'s DPDP Act, HIPAA in the US and GDPR in Europe.'),
 h3('Key design decisions'),
 ul(['<strong>Patient identity</strong>: one patient across all branches, identified by a medical record number (MRN); MDM to merge duplicates from different branches',
     '<strong>Coded clinical data</strong>: diagnoses as ICD-10 codes, not free text, so they can be analysed; one primary diagnosis per admission',
     '<strong>Admission as an episode</strong> with admitted and discharged timestamps; NULL discharge means still admitted',
     '<strong>Privacy by design</strong>: personal identifiers kept in the patient table only, column-level masking, access by role and purpose, full audit of reads',
     '<strong>Analytics on pseudonymised data</strong>: facts use a surrogate patient key; names and phone numbers never reach the warehouse']),
 model('hosp', HOSP_DDL, HOSP_DATA),
 h3('Average length of stay and 30-day readmissions'),
 db.q('''SELECT h.name AS hospital,
       COUNT(*)                                                                    AS admissions,
       ROUND(AVG(DATE_DIFF('hour', admitted_at, discharged_at)) / 24.0, 1)         AS avg_los_days,
       COUNT(*) FILTER (WHERE discharged_at IS NULL)                               AS currently_admitted
FROM admission a JOIN hospital h USING (hospital_id)
GROUP BY h.name ORDER BY h.name;'''),
 db.q('''WITH ordered AS (
  SELECT patient_id, admission_id, admitted_at, discharged_at,
         LEAD(admitted_at) OVER (PARTITION BY patient_id ORDER BY admitted_at) AS next_admission
  FROM admission
)
SELECT 'P' || LPAD(CAST(patient_id AS VARCHAR), 4, '0') AS patient_ref,     -- pseudonymised in output
       admission_id, discharged_at::DATE AS discharged,
       next_admission::DATE AS readmitted,
       DATE_DIFF('day', discharged_at, next_admission) AS days_between
FROM ordered
WHERE next_admission IS NOT NULL AND next_admission <= discharged_at + INTERVAL 30 DAY;'''),
 db.q('''SELECT d.name AS department, COUNT(b.bed_id) AS beds,
       COUNT(a.admission_id) AS occupied_now,
       ROUND(100.0 * COUNT(a.admission_id) / COUNT(b.bed_id), 0) AS occupancy_pct
FROM department d
JOIN bed b USING (dept_id)
LEFT JOIN admission a ON a.bed_id = b.bed_id AND a.discharged_at IS NULL
GROUP BY d.name ORDER BY d.name;'''),
 h3('Analytics model'),
 table(['Table', 'Type and grain'], [
  ['fact_admission', 'Accumulating snapshot: one row per admission with admit, discharge, length of stay, cost, readmission flag'],
  ['fact_appointment', 'One row per appointment with status (no-show analysis)'],
  ['fact_bed_daily', 'Periodic snapshot: occupancy per bed per day'],
  ['bridge_admission_diagnosis', 'Multi-valued diagnoses per admission'],
  ['dim_patient (pseudonymised, age band not birth date), dim_doctor, dim_department, dim_hospital, dim_diagnosis (ICD-10 hierarchy), dim_date', 'Dimensions'],
 ]),
 say('"A hospital model centres on the patient, identified across branches by an MRN, with admissions as episodes, ICD-10 coded diagnoses through a bridge, beds and billing. Privacy drives the design: identifiers stay in one restricted table, analytics uses pseudonymised keys and age bands, and access is audited. Key metrics like length of stay, 30-day readmission and bed occupancy come from an admission accumulating snapshot and a daily bed snapshot."'),
]))

def sections():
    return S
