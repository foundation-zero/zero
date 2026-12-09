/*
 * The sub groups of the energy dashboards, with a short name for those whose full name doesn't fit a box of
 * the treemaps. A sub group without a short name, or without a row, keeps its full name. Keyed on main group
 * and sub group, as the same sub group name can be in two main groups (Lighting). Created by a macro for the
 * same reason as load_24vdc_metadata: a Greptime table needs a time index, which dbt seeds can't give.
 */

{% macro load_sub_group_metadata() %}

    {% set query %}
        DROP TABLE IF EXISTS sub_group_metadata;

        CREATE TABLE sub_group_metadata (
            ts TIMESTAMP,
            main_group STRING,
            sub_group STRING,
            short_name STRING,
            TIME INDEX (ts),
            PRIMARY KEY (main_group, sub_group)
        );

        -- Every sub group of the energy dashboards; short_name is NULL where the full name is short enough.
        -- Propulsion / Propulsion are the 24 VDC breakers of the thruster control cabinets, which have no sub
        -- group in dc_24v_metadata.
        INSERT INTO sub_group_metadata (ts, main_group, sub_group, short_name)
        VALUES
            ('1970-01-01 00:00:00', 'Shore', 'Shore power converter PS', NULL),
            ('1970-01-01 00:00:00', 'Shore', 'Shore power converter SB', NULL),
            ('1970-01-01 00:00:00', 'Solar', 'Main bimini', NULL),
            ('1970-01-01 00:00:00', 'Solar', 'Owners bimini', NULL),
            ('1970-01-01 00:00:00', 'Hydrogeneration', 'Thrusters', NULL),
            ('1970-01-01 00:00:00', 'Domestic', 'Crew', NULL),
            ('1970-01-01 00:00:00', 'Domestic', 'Crew & laundry', 'Laundry'),
            ('1970-01-01 00:00:00', 'Domestic', 'Galley', NULL),
            ('1970-01-01 00:00:00', 'Domestic', 'Guest area', NULL),
            ('1970-01-01 00:00:00', 'Domestic', 'Guest cabins', 'Guest cab.'),
            ('1970-01-01 00:00:00', 'Domestic', 'KNX', NULL),
            ('1970-01-01 00:00:00', 'Domestic', 'Lighting', NULL),
            ('1970-01-01 00:00:00', 'HVAC', 'Air handling units', 'AHU'),
            ('1970-01-01 00:00:00', 'HVAC', 'Chiller', NULL),
            ('1970-01-01 00:00:00', 'HVAC', 'Fan coil units', 'FCU'),
            ('1970-01-01 00:00:00', 'HVAC', 'Other', NULL),
            ('1970-01-01 00:00:00', 'HVAC', 'Ventilation', 'Vent.'),
            ('1970-01-01 00:00:00', 'Propulsion', 'Propulsion', 'Thr. control'),
            ('1970-01-01 00:00:00', 'Propulsion', 'Thrusters', NULL),
            ('1970-01-01 00:00:00', 'Propulsion', 'Thrusters (unallocated)', 'Thrusters (rest)'),
            ('1970-01-01 00:00:00', 'Technical', '24VDC unallocated', '24VDC (rest)'),
            ('1970-01-01 00:00:00', 'Technical', '700VDC unallocated', '700VDC (rest)'),
            ('1970-01-01 00:00:00', 'Technical', 'AC unallocated', 'AC (rest)'),
            ('1970-01-01 00:00:00', 'Technical', 'Bilge/FiFi', NULL),
            ('1970-01-01 00:00:00', 'Technical', 'Cooling', NULL),
            ('1970-01-01 00:00:00', 'Technical', 'Fresh water', NULL),
            ('1970-01-01 00:00:00', 'Technical', 'Grey water', NULL),
            ('1970-01-01 00:00:00', 'Technical', 'Lighting', NULL),
            ('1970-01-01 00:00:00', 'Technical', 'NavComm', NULL),
            ('1970-01-01 00:00:00', 'Technical', 'Other', NULL),
            ('1970-01-01 00:00:00', 'Technical', 'Technical', 'Tech.'),
            ('1970-01-01 00:00:00', 'Technical', 'THRS', NULL),
            ('1970-01-01 00:00:00', 'Technical', 'Technical water', 'Tech. water'),
            ('1970-01-01 00:00:00', 'Losses', 'Grid converters', 'uGrid'),
            ('1970-01-01 00:00:00', 'Losses', 'Shore converters', 'ESI');
    {% endset %}

    {% do log("Create sub group metadata table and insert data...", info=True) %}
    {% do run_query(query) %}
    {% do log("Success! Data has been loaded.", info=True) %}

{% endmacro %}
