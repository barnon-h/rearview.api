-- The columns train.py needs, one row per distinct listing.

select
    listings.listing_key,
    listings.model_year,
    listings.miles,
    vehicles.make,
    vehicles.model,
    listings.price_usd
from {{ ref('fct_listings') }} as listings
inner join {{ ref('dim_vehicle') }} as vehicles
    on listings.vehicle_key = vehicles.vehicle_key
