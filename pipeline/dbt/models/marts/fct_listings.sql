-- One row per distinct listing: keys to the dimensions, plus the numbers.

select
    listings.listing_key,
    {{ surrogate_key(['listings.vehicle_name']) }} as vehicle_key,
    listings.model_year,
    bands.mileage_band_key,
    listings.miles,
    listings.price_usd,
    listings.times_in_file,
    listings.name_repair <> 'none' as was_name_repaired
from {{ ref('int_listings_deduplicated') }} as listings
left join {{ ref('dim_mileage_band') }} as bands
    on listings.miles between bands.min_miles and bands.max_miles
