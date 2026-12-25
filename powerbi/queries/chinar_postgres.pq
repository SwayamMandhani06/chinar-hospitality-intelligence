// Power Query M — Restricted PostgreSQL Connection (chinar_reader role)
// Usage: Create a parameter `PgHost` = "127.0.0.1:5433", `PgDatabase` = "chinar_dev",
//        `DatasetScope` = "B-chinar-513d6eeeaacf52", and load each view via
//        `Value.NativeQuery` with explicit RLS dataset scope binding.
// Security: Connect ONLY as `chinar_reader` (read-only on non-private v_bi_* views;
//           no customer pseudonym/RFM views or write tables are accessible).

let
    LoadView = (ViewName as text) as table =>
        let
            Source = PostgreSQL.Database(PgHost, PgDatabase),
            AllowedViews = {
                "v_bi_dim_dataset",
                "v_bi_dim_date",
                "v_bi_dim_outlet",
                "v_bi_dim_category",
                "v_bi_dim_dish",
                "v_bi_dim_ingredient",
                "v_bi_fact_sales_orders",
                "v_bi_fact_sales_lines",
                "v_bi_fact_inventory_lots",
                "v_bi_fact_inventory_movements",
                "v_bi_fact_catering_events",
                "v_bi_fact_waste",
                "v_bi_fact_expenses",
                "v_bi_fact_shrinkage",
                "v_bi_fact_forecasts",
                "v_bi_fact_customer_segments",
                "v_bi_reconciliation_summary"
            },
            Validated =
                if List.Contains(AllowedViews, ViewName) then
                    ViewName
                else
                    error Error.Record("ValidationError", "View not allowlisted for Power BI reader: " & ViewName),
            SqlText =
                "SELECT v.* FROM (SELECT set_config('chinar.dataset_id', @scope, false) AS s OFFSET 0) ctx " &
                "CROSS JOIN LATERAL (SELECT * FROM public." & Validated & " WHERE dataset_id = @scope AND ctx.s IS NOT NULL OFFSET 0) v;",
            Result = Value.NativeQuery(
                Source,
                SqlText,
                [scope = DatasetScope],
                [EnableFolding = false]
            )
        in
            Result
in
    LoadView
