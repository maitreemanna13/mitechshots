"""Cost analysis over records shaped like Databricks' system.billing.usage table.

Column names follow the documented table (usage_date, sku_name, usage_quantity, usage_unit, custom_tags,
usage_metadata, record_type). record_type is ORIGINAL, RETRACTION or RESTATEMENT: a correction arrives as a
RETRACTION with a negative quantity plus a RESTATEMENT, so totals must add every record. SKU names and prices in
the lab are illustrative; real prices come from system.billing.list_prices or your contract.
"""
from collections import defaultdict


def cost(record, prices):
    return record['usage_quantity'] * prices[record['sku_name']]


def total(records, prices, only_original=False):
    return sum(cost(r, prices) for r in records if not only_original or r['record_type'] == 'ORIGINAL')


def by_tag(records, prices, tag):
    out = defaultdict(float)
    for r in records:
        out[r['custom_tags'].get(tag, '(untagged)')] += cost(r, prices)
    return dict(sorted(out.items()))


def jobs_on_all_purpose(records, prices):
    """Scheduled job runs billed on all-purpose compute: usage with a job_id under an all-purpose SKU."""
    out = defaultdict(float)
    for r in records:
        if r['usage_metadata'].get('job_id') and 'ALL_PURPOSE' in r['sku_name']:
            out[r['usage_metadata']['job_id']] += cost(r, prices)
    return dict(sorted(out.items()))
