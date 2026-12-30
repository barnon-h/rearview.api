-- Put the detached digits back into the name, then split it into make, model and cab.

with listings as (

    select * from {{ ref('stg_carvana__listings') }}

),

repaired as (

    select
        listings.*,
        case
            when listings.detached_digits is null then trim(listings.raw_name)
            -- 1. Known odd cases, looked up by hand: "Toyota Runner" + 4 = "Toyota 4Runner"
            when overrides.vehicle_name is not null then overrides.vehicle_name
            -- 2. A double space marks the gap: "BMW  Series" + 3 = "BMW 3 Series"
            when listings.raw_name like '%  %'
                then regexp_replace(listings.raw_name, '  ', ' ' || listings.detached_digits || ' ')
            -- 3. Otherwise they go on the end: "BMW X" + 3 = "BMW X3"
            else listings.raw_name || listings.detached_digits
        end as vehicle_name,
        case
            when listings.detached_digits is null then 'none'
            when overrides.vehicle_name is not null then 'override'
            when listings.raw_name like '%  %' then 'filled gap'
            else 'appended'
        end as name_repair
    from listings
    left join {{ ref('vehicle_name_overrides') }} as overrides
        on listings.raw_name = overrides.raw_name
        and listings.detached_digits = overrides.detached_digits

),

with_make as (

    select
        *,
        case
            {% for make in var('two_word_makes') -%}
            when vehicle_name like '{{ make }} %' then '{{ make }}'
            {% endfor -%}
            else split_part(vehicle_name, ' ', 1)
        end as make,
        -- Pickup cab, such as "Crew Cab". Null for everything else.
        substring(vehicle_name from '(\S+ Cab)$') as cab_style
    from repaired

)

select
    source_row_number,
    vehicle_name,
    make,
    trim(
        regexp_replace(substr(vehicle_name, length(make) + 1), '\S+ Cab$', '')
    ) as model,
    cab_style,
    model_year,
    miles,
    price_usd,
    name_repair
from with_make
