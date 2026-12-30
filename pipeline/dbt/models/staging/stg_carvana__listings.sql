-- Give each column a proper type and split the year field.
--
-- The scraper took every digit out of the car's name and stuck it on the end of
-- the year, so a 2017 BMW X3 arrives as name "BMW X", year "20173". The first
-- four characters are the year. Anything after that belongs to the name.

select
    source_row_number,
    -- Only trim the left side: "Chrysler " keeps the gap where "300" used to be
    ltrim(name)                      as raw_name,
    left(trim(year), 4)::integer     as model_year,
    nullif(substr(trim(year), 5), '') as detached_digits,
    miles::integer                   as miles,
    price::integer                   as price_usd,
    loaded_at
from {{ source('raw', 'carvana_listings') }}
