"""Part 6 of Project Walkthrough 2: where data modelling happens. Tested in test_iceberg_model.py."""
from docmerge import *
from architect_modelling import summary

VAULT = '''
-- Hub: one row per business key (LEI), whichever source sent it first
CREATE TABLE risk.silver.hub_counterparty (
  counterparty_hk STRING, lei STRING, load_dts TIMESTAMP, record_source STRING) USING iceberg;

INSERT INTO risk.silver.hub_counterparty
SELECT sha2(lei, 256), lei, MIN(load_dts), MIN_BY(source, load_dts)
FROM bronze_counterparty b
WHERE NOT EXISTS (SELECT 1 FROM risk.silver.hub_counterparty h WHERE h.lei = b.lei)
GROUP BY lei;

-- Satellite: descriptive attributes, a new row only when they really change
INSERT INTO risk.silver.sat_counterparty_details
SELECT counterparty_hk, load_dts, hash_diff, name, rating, record_source FROM (
  SELECT sha2(lei, 256) AS counterparty_hk, load_dts,
         sha2(concat_ws('|', upper(name), rating), 256) AS hash_diff,
         name, rating, source AS record_source,
         LAG(sha2(concat_ws('|', upper(name), rating), 256))
           OVER (PARTITION BY lei ORDER BY load_dts, source) AS prev_hash
  FROM bronze_counterparty)
WHERE prev_hash IS NULL OR prev_hash <> hash_diff;'''

STAR_DIAGRAM = '''
                    dim_counterparty (SCD2)                dim_book
                    counterparty_sk, lei, rating,          book_sk, book, desk,
                    ultimate_parent_lei,                   legal_entity
                    valid_from, valid_to                        |
                              |                                 |
                              +-----------+     +---------------+
                                          |     |
   dim_date  ------------------  fact_position_eod  ------------------  dim_currency
                                 grain: one row per position per business date
                                 notional, market_value
                                          |
                                     dim_instrument'''

FACT = '''
CREATE TABLE risk.gold.fact_position_eod (
  business_date   DATE,
  position_id     STRING,
  counterparty_sk BIGINT,
  book_sk         BIGINT,
  currency        STRING,
  notional        DECIMAL(18,2),
  market_value    DECIMAL(18,2))
USING iceberg
PARTITIONED BY (days(business_date))
COMMENT 'Grain: one row per position per business date';

INSERT INTO risk.gold.fact_position_eod
SELECT p.business_date, p.position_id, c.counterparty_sk, b.book_sk,
       p.currency, p.notional, p.market_value
FROM silver_positions p
JOIN risk.gold.dim_counterparty c
  ON  c.lei = p.lei
  AND p.business_date BETWEEN c.valid_from AND c.valid_to   -- version valid on the business date
JOIN risk.gold.dim_book b ON b.book = p.book;

ALTER TABLE risk.gold.fact_position_eod CREATE TAG `eod_2026_11_03`;'''

ROLLUP = '''
SELECT c.ultimate_parent_lei, b.desk,
       SUM(f.notional)     AS notional,
       SUM(f.market_value) AS market_value
FROM risk.gold.fact_position_eod VERSION AS OF 'eod_2026_11_03' f
JOIN risk.gold.dim_counterparty c ON f.counterparty_sk = c.counterparty_sk
JOIN risk.gold.dim_book b         ON f.book_sk = b.book_sk
WHERE f.business_date = DATE '2026-11-03'
GROUP BY c.ultimate_parent_lei, b.desk;'''

BLOCKS = [
 h3('6. Where data modelling happens'),
 p('Modelling is not one step. It starts <strong>before anything is built</strong>, and then each layer uses a different kind of modelling: almost none in bronze, the main conformed model in silver, dimensional models in gold, and metric definitions in the semantic layer.'),
 table(['Stage or layer', 'Modelling style', 'In the risk project', 'Who leads it'], [
  ['Design phase (before build)', 'Conceptual and logical model', 'Entities and relationships: trade, position, counterparty, legal-entity hierarchy, instrument, book, collateral, market data, risk measure; CDEs per report; bus matrix', 'Data architect with risk SMEs and data owners'],
  ['Bronze', 'Source-aligned: no business model', 'Each of the 50 sources as delivered, plus load metadata; physical choices only (append-only, partitioned by load date)', 'Data engineers'],
  ['Silver', 'Conformed / canonical model, often <strong>Data Vault</strong> in banks', 'One trade and position model across Murex, Calypso and Summit; golden MDM keys; SCD2 history; business_date; bitemporal where regulators need it', 'Data architect and modellers'],
  ['Gold', '<strong>Dimensional</strong> (star schemas) and report marts', 'fact_position_eod, fact_exposure, fact_risk_result with conformed counterparty, book, instrument, date and currency dimensions; COREP and IFRS 9 marts', 'Modellers with analytics engineers'],
  ['Semantic layer', 'Metric definitions', 'VaR, Expected Shortfall, exposure at default, expected credit loss defined once (Trino views or a semantic layer)', 'Analytics engineers with risk owners'],
 ]),
 p('<strong>Design phase.</strong> Before the first pipeline, agree the conceptual and logical model with risk analysts, finance and data owners: which entities exist, how they relate (a counterparty belongs to a legal-entity hierarchy; a trade sits in a book; a position is a trade valued on a business date) and which <strong>critical data elements</strong> each regulatory report needs. Keep it in an ER tool (erwin, SqlDBM) or in Collibra next to the glossary, so the physical layers are built from one agreed picture.'),
 p('<strong>Bronze.</strong> Do not model business meaning here. Bronze must reflect each source exactly, so that silver can be rebuilt when the model changes. Modelling bronze couples you to source quirks too early.'),
 p('<strong>Silver: where the real modelling happens.</strong> The 50 sources become one consistent model. Many banks choose <strong>Data Vault 2.0</strong> here, because new sources add satellites without redesign, and every row keeps its load time and record source for audit. <strong>Hubs</strong> hold business keys, <strong>links</strong> hold relationships, and <strong>satellites</strong> hold descriptive history:'),
 pre(VAULT),
 table(['Table', 'Rows', 'Why'], [
  ['hub_counterparty', '2', 'LEI-ACME-UK arrived from both Murex and the loans system but is one business key; LEI-ACME-DE is the second'],
  ['sat_counterparty_details', '3', 'UK at rating A, UK downgraded to BBB on 3 November, DE at A. The loans system\'s upper-case copy of the same name produced no new row, because the hash of the upper-cased values was unchanged'],
 ]),
 note('Tested on Spark 3.5 with Iceberg 1.6.1. Data Vault is optional: a conformed 3NF-style model with SCD2 works too, and is simpler for smaller teams. Choose Data Vault when there are many sources, frequent source changes and strict audit requirements, which describes most bank risk platforms.'),
 p('<strong>Gold: dimensional modelling for consumers.</strong> Each fact table has a declared grain, and conformed dimensions are shared by every fact, so exposures, positions and risk results can be compared and combined (see <em>Joining Two Fact Tables</em> for why facts are combined through dimensions, not joined directly):'),
 pre(STAR_DIAGRAM),
 table(['Fact table', 'Grain', 'Main measures'], [
  ['fact_position_eod', 'One row per position per business date', 'Notional, market value, sensitivities'],
  ['fact_exposure', 'One row per counterparty, netting set and business date', 'Exposure at default, potential future exposure, collateral'],
  ['fact_risk_result', 'One row per risk run, book and risk measure', 'VaR, Expected Shortfall, stress losses'],
  ['fact_ecl', 'One row per facility and reporting date', 'Stage, PD, LGD, EAD, expected credit loss'],
 ]),
 pre(FACT),
 p('Querying the 3 November end-of-day tag, rolled up to the ultimate parent through the counterparty hierarchy:'),
 pre(ROLLUP),
 table(['ultimate_parent_lei', 'desk', 'notional', 'market_value'], [
  ['LEI-ACME-GRP', 'FX', '1,000,000.00', '15,000.00'],
  ['LEI-ACME-GRP', 'Rates', '3,250,000.00', '-2,000.00'],
 ]),
 note('Tested on Iceberg 1.6.1: the grain test found 0 duplicates on (business_date, position_id). Position P1 picked counterparty version 1 (rating A) on 2 November and version 2 (rating BBB) on 3 November, because the surrogate key is resolved for the business date at load time. The roll-up adds both Acme entities to one group, which is the aggregation BCBS 239 and large-exposure rules require.'),
 p('<strong>Semantic layer.</strong> Risk measures are defined once, for example as governed Trino views or in a semantic layer, so Tableau, Power BI and the regulatory reporting tool compute VaR or exposure at default the same way. The definitions link to the CDEs in Collibra.'),
 p('<strong>Physical modelling runs through every layer</strong>: Iceberg partitioning (business date, buckets on counterparty), sort order for common filters, copy-on-write or merge-on-read per table, and table properties carrying owner and classification. All models are versioned in dbt and must pass the metadata CI gate below.'),
 summary(['"Modelling starts before the build: I agree a conceptual and logical model with risk SMEs and data owners, anchored on the critical data elements behind each report. Bronze is not modelled; it mirrors the 50 sources. Silver is where the real modelling happens: a conformed trade and position model with golden MDM keys and SCD2 history, often as Data Vault in banks because it absorbs many changing sources and keeps full auditability. Gold is dimensional: star schemas with a declared grain, such as one row per position per business date, and conformed counterparty, book and instrument dimensions with SCD2 keys resolved for the business date. Risk metrics are defined once in the semantic layer. Every model is versioned in dbt and passes the metadata CI gate."']),
]
