-- Any digits split off the year must appear in the repaired name.

select
    staged.source_row_number,
    staged.raw_name,
    staged.detached_digits,
    repaired.vehicle_name
from {{ ref('stg_carvana__listings') }} as staged
inner join {{ ref('int_vehicle_names_repaired') }} as repaired
    on staged.source_row_number = repaired.source_row_number
where staged.detached_digits is not null
    and position(staged.detached_digits in repaired.vehicle_name) = 0
