# zero-modbus-bridge

## Settings

`ModbusSettings` reads, from the environment or a `.env` file:

| Variable | Default | Meaning |
|----------|---------|---------|
| `MODBUS_HOST`, `MODBUS_PORT` | | The Modbus TCP gateway. |
| `MODBUS_PROBE_INTERVAL` | `10` | Seconds between reads of all topics. |

A bridge that can run with units missing from the bus also inherits
`IgnoredUnitsSettings`, which reads `MODBUS_IGNORE_UNITS`: comma-separated unit
ids (1-247) not to poll or command. It applies them by passing its topics through
`connected_topics` and its commands through `connected_commands`; bridges
without it do not take the variable.
