# Walk downstream from one column, level by level
frontier = {("prod_sales.silver.customer", "email")}
seen = set()
while frontier:
    pairs = " OR ".join(
        f"(source_table_full_name = '{t}' AND source_column_name = '{c}')"
        for t, c in frontier)
    rows = spark.sql(f"""
        SELECT DISTINCT target_table_full_name AS t, target_column_name AS c
        FROM system.access.column_lineage
        WHERE ({pairs}) AND target_table_full_name IS NOT NULL""").collect()
    frontier = {(r.t, r.c) for r in rows} - seen
    seen |= frontier
print(sorted(seen))   # every downstream column that carries email