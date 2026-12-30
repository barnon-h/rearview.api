-- Typical price of each model by year. Ready for a dashboard.

select
    vehicles.make,
    vehicles.model,
    listings.model_year,
    count(*) as listing_count,
    percentile_cont(0.5) within group (order by listings.price_usd)::integer as median_price_usd,
    round(avg(listings.miles))::integer as average_miles
from {{ ref('fct_listings') }} as listings
inner join {{ ref('dim_vehicle') }} as vehicles
    on listings.vehicle_key = vehicles.vehicle_key
group by vehicles.make, vehicles.model, listings.model_year
