{# Fails for any row outside [min_value, max_value]. Use as `between` in a yml file. #}
{% test between(model, column_name, min_value, max_value) %}
    select *
    from {{ model }}
    where {{ column_name }} not between {{ min_value }} and {{ max_value }}
{% endtest %}
