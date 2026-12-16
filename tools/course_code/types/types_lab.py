"""Module 12 lab: convert Oracle and Teradata DDL to Delta, then test the values that break."""
from datetime import datetime

import typemap as T

ORACLE = '''CREATE TABLE CLAIMS.CLAIM (
  CLAIM_ID NUMBER(12) NOT NULL, POLICY_NO CHAR(10), STATUS VARCHAR2(20 CHAR), AMOUNT NUMBER(14,2),
  RESERVE_RATE NUMBER, SCORE FLOAT, OPENED DATE, UPDATED_AT TIMESTAMP(6) WITH TIME ZONE,
  NOTES CLOB, DOC_HASH RAW(32), ROUNDED_LIMIT NUMBER(7,-3))'''

TERADATA = '''CREATE TABLE POLICY.COVER (
  COVER_ID INTEGER, TIER BYTEINT, PREMIUM DECIMAL(18,2), VALID PERIOD(DATE), WAIT_DAYS INTERVAL DAY(4),
  START_DT DATE, FX_RATE DECIMAL(40,12))'''


def main():
    for name, ddl, dialect in [('Oracle', ORACLE, 'oracle'), ('Teradata', TERADATA, 'teradata')]:
        out, warnings = T.convert_ddl(ddl, dialect)
        print(f'{name} DDL converted:')
        print(out)
        print(f'   {len(warnings)} warnings:')
        for col, w in warnings:
            print(f'   - {col}: {w}')
        print()

    print('Value checks')
    rates = ['0.0425', '0.03125', '1.5', '0.000000123456789012', '12']
    print(f'1. RESERVE_RATE (unbounded NUMBER) profiled from {len(rates)} values: suggested DECIMAL{T.profile_decimal(rates)}')
    for v in rates:
        q, lost = T.fit_decimal(v, 38, 10)
        print(f'   default DECIMAL(38,10): {v:<22} -> {q:f}{"   digits lost" if lost else ""}')
    q, lost = T.fit_decimal('123456789012.34', 14, 2)
    print(f'   AMOUNT 123456789012.34 into DECIMAL(14,2): {q} (fits)')
    q, lost = T.fit_decimal('1234567890123.40', 14, 2)
    print(f'   AMOUNT 1234567890123.40 into DECIMAL(14,2): {q} (overflow: reject or widen)')

    opened = datetime(2026, 3, 29, 14, 32, 5)
    print(f'2. OPENED (Oracle DATE) {opened}: as DATE {T.oracle_date_as_date(opened)} (time lost); as TIMESTAMP_NTZ kept')

    for v in ['2026-03-29T01:30:00+00:00', '2026-03-29T03:30:00+02:00']:
        print(f'3. UPDATED_AT {v} -> {T.to_utc(v).isoformat()} UTC (offset not kept)')

    padded, plain = T.char_compare('PX12', 'PX12      ', 10)
    print(f'4. POLICY_NO CHAR(10) "PX12" = "PX12      ": Oracle {padded}, Spark STRING {plain}')

    print(f'5. STATUS "" in Oracle is stored as {T.oracle_empty("")}: '
          f'WHERE status = \'\' finds nothing there; on Delta it finds empty strings')

    print(f'6. SCORE as DOUBLE: 0.1 + 0.2 = {0.1 + 0.2!r}; as DECIMAL: {T.fit_decimal("0.3", 10, 2)[0]}')


if __name__ == '__main__':
    main()
