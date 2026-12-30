-- One row per listing. The file repeats many cars line for line.
--
-- There is no listing ID or VIN, so two rows count as the same listing when name,
-- year, exact mileage and price all match. Two different cars sharing all four,
-- down to the mile, is very unlikely.

select
    {{ surrogate_key(['vehicle_name', 'model_year', 'miles', 'price_usd']) }} as listing_key,
    vehicle_name,
    make,
    model,
    cab_style,
    model_year,
    miles,
    price_usd,
    name_repair,
    count(*)               as times_in_file,
    min(source_row_number) as first_source_row
from {{ ref('int_vehicle_names_repaired') }}
group by
    vehicle_name, make, model, cab_style, model_year, miles, price_usd, name_repair
