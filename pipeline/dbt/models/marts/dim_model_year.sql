-- One row per model year, with age measured from the newest year in the data.

with years as (

    select distinct model_year
    from {{ ref('int_listings_deduplicated') }}

),

aged as (

    select
        model_year,
        max(model_year) over () - model_year as years_behind_newest
    from years

)

select
    model_year,
    years_behind_newest,
    case
        when years_behind_newest <= 2 then '0 to 2 years'
        when years_behind_newest <= 5 then '3 to 5 years'
        when years_behind_newest <= 8 then '6 to 8 years'
        else '9 years and over'
    end as age_group
from aged
