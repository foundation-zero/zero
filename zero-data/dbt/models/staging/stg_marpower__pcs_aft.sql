-- The AFT propulsion control system, with only the battery totals the PMS sends it (the same values reach the FWD
-- system).
{% set measurements = [
  'number_of_power_packs_connected',
  'total_so_c_avail_batteries',
  'total_energy_avail_batteries',
  'total_power_batteries',
] %}

select
  "timestamp" as ts,
  "topic",
  {%- for measurement in measurements %}
  "{{ measurement }}__has_value",
  "{{ measurement }}__is_valid",
  "{{ measurement }}__timestamp",
  "{{ measurement }}__value"{{ "," if not loop.last }}
  {%- endfor %}
from {{ source('raw', 'marpower__150000_propulsion__pcs_aft') }}
where "topic" is not null
