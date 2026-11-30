-- The battery totals of the PMS: how many packs are connected, their state of charge (%) and energy (kWh), and the
-- net battery power (kW, positive when discharging). The SoC and energy only cover the connected packs, and read 0
-- while none is connected.
select
    ts,
    topic,
    number_of_power_packs_connected__value as packs,
    total_so_c_avail_batteries__value      as soc,
    total_energy_avail_batteries__value    as energy,
    total_power_batteries__value           as power
from {{ ref('stg_marpower__pcs_aft') }}
where number_of_power_packs_connected__has_value is true
and number_of_power_packs_connected__is_valid is true
and total_so_c_avail_batteries__has_value is true
and total_so_c_avail_batteries__is_valid is true
and total_energy_avail_batteries__has_value is true
and total_energy_avail_batteries__is_valid is true
and total_power_batteries__has_value is true
and total_power_batteries__is_valid is true
