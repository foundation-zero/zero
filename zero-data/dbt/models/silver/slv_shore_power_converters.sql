-- Both sides of each ESI shore power converter module, in W: the AC power it draws from shore and the DC
-- power it delivers to the 700 VDC bus (battery-side current × voltage), with its running state.
--
-- While a module is idle the DC current drifts away from 0 (07-12-tbc1a up to about +1.9 A, ≈ +1.2 kW). The
-- converter re-calibrates its current offset each time it starts (ESI manual MMEN09, DC state 2), so the
-- reading is correct while it runs; the gold views count a module only while it runs (ZERO-2737).
select
    ts,
    topic,
    technical_name                                          as module,
    case
        when technical_name like '07-11-%' then 'Shore power converter PS'
        when technical_name like '07-12-%' then 'Shore power converter SB'
    end                                                     as converter,
    running__value                                          as running,
    -- TODO: The ESI source reports kW; it should report W. Once the source is changed
    -- to W, remove this conversion (* 1000).
    esi_ac_bus_active_power_3_phase__value * 1000           as ac_power,
    esi_battery_current__value * esi_battery_voltage__value as dc_power
from {{ ref('stg_marpower__esi') }}
where technical_name in ('07-11-tbc1a', '07-11-tbc1b', '07-12-tbc1a', '07-12-tbc1b')
and esi_ac_bus_active_power_3_phase__has_value is true
and esi_ac_bus_active_power_3_phase__is_valid is true
and esi_ac_bus_active_power_3_phase__value is not null
and esi_battery_current__has_value is true
and esi_battery_current__is_valid is true
and esi_battery_current__value is not null
and esi_battery_voltage__has_value is true
and esi_battery_voltage__is_valid is true
and esi_battery_voltage__value is not null
and running__has_value is true
and running__is_valid is true
and running__value is not null
