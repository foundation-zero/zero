# zero-modbus-bridge

## Settings

`ModbusSettings` reads, from the environment or a `.env` file:

| Variable | Default | Meaning |
|----------|---------|---------|
| `MODBUS_HOST`, `MODBUS_PORT` | | The Modbus TCP gateway. |
| `MODBUS_PROBE_INTERVAL` | `10` | Seconds between reads of all topics. |
| `MODBUS_IGNORE_UNITS` | empty | Comma-separated unit ids not to poll or command. |

A bridge applies `MODBUS_IGNORE_UNITS` by passing its topics through
`ModbusSettings.connected_topics` before it builds the bridge and its commands.
