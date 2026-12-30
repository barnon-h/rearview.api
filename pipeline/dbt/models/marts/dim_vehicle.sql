-- One row per vehicle name: what the car is, without the year.

select distinct
    {{ surrogate_key(['vehicle_name']) }} as vehicle_key,
    vehicle_name,
    make,
    model,
    coalesce(cab_style, 'Not a pickup') as cab_style
from {{ ref('int_listings_deduplicated') }}
