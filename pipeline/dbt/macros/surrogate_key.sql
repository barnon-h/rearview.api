{# One stable key from several columns. The separator stops ('ab','c') and ('a','bc') from matching. #}
{% macro surrogate_key(columns) -%}
    md5(concat_ws('|', {% for column in columns %}{{ column }}::text{% if not loop.last %}, {% endif %}{% endfor %}))
{%- endmacro %}
