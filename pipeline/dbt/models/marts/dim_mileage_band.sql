-- One row per mileage range. Defined in seeds/mileage_bands.csv.

select
    mileage_band_key,
    mileage_band,
    min_miles,
    max_miles
from {{ ref('mileage_bands') }}
