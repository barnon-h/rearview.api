-- Every line of the source file must be accounted for in the fact table.
-- Returns a row, and so fails, if the totals differ.

with raw_rows as (
    select count(*) as total from {{ source('raw', 'carvana_listings') }}
),

fact_rows as (
    select sum(times_in_file) as total from {{ ref('fct_listings') }}
)

select
    raw_rows.total  as rows_in_file,
    fact_rows.total as rows_in_fact
from raw_rows
cross join fact_rows
where raw_rows.total is distinct from fact_rows.total
