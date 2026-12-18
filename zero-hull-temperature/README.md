# zero-hull-temperature

Service that reads hull temperature sensor data from a Modbus TCP device and publishes it to an MQTT broker. Designed for use on a vessel where hull temperature measurement is controlled by an AMCS relay signal.

See also: 6.17 Hull temperature measurement in AMCS FDS, and 9445016 Hull temperature sensor positions.pdf.

## Overview

The application reads temperatures from a set of hull-mounted probes via Modbus TCP holding registers. Before reading, it sends an activation command to the AMCS over MQTT (`HullTemperatureMeasurementOn` on `marpower/45-amcs/plc/keb1/Command`) to switch on the measurement relay. After reading, it publishes the results as a JSON payload to a configurable MQTT topic.

## Requirements

- Python >= 3.13.1
- A Modbus TCP server exposing the hull temperature registers
- An MQTT broker

## Installation

With [uv](https://docs.astral.sh/uv/):

```bash
uv sync --locked
```

## Configuration

Settings are read from environment variables or a `.env` file. Both base settings fields
(`mqtt_host`, `mqtt_port`, `mqtt_username`, `mqtt_password`, `modbus_host`, `modbus_port`)
and fields declared on a subcommand itself (e.g. `run`/`stub`'s `activate_topic`) map to
unprefixed, upper-cased variables (`MQTT_HOST`, `MODBUS_HOST`, `ACTIVATE_TOPIC`, ...).
`CliApp` instantiates each subcommand as its own settings model with an empty `env_prefix`,
so a subcommand prefix (e.g. `RUN__ACTIVATE_TOPIC`) is *not* recognised.

`LOG_LEVEL` and `LOG_FORMAT` set the log level and format, from the environment only: see
[zero-logging](../packages/py/zero-logging).

For a full list of options for each subcommand, use `--help`:

```bash
uv run python -m zero_hull_temperature <command> --help
```

## Usage

### Running

There is no installed CLI entry point, so run the application as a Python module:

```bash
uv run python -m zero_hull_temperature <command> [options]
```

### Commands

#### `run` — Periodic temperature publishing

Reads temperatures on a fixed interval and publishes them to an MQTT topic.

```bash
uv run python -m zero_hull_temperature run \
  --modbus-host <host> --modbus-port 502 \
  --mqtt-host <host> --mqtt-port 1883 \
  --activate-topic marpower/45-amcs/plc/keb1/Command \
  --activate-json-path '$.HullTemperatureMeasurementOn'
```

| Option | Description | Default |
|---|---|---|
| `--activate-topic` | MQTT topic used to switch the relay | `marpower/45-amcs/plc/keb1/Command` |
| `--activate-json-path` | JSONPath within the activate topic payload | `$.HullTemperatureMeasurementOn` |

#### `read` — Single one-shot read (with MQTT relay activation)

```bash
uv run python -m zero_hull_temperature read \
  --modbus-host <host> --modbus-port 502 \
  --mqtt-host <host> --mqtt-port 1883
```

#### `read-skip-mqtt` — Single one-shot read (no relay activation, no MQTT)

Reads the Modbus registers once, without toggling the relay or
connecting to MQTT, and prints the resulting temperature payload to stdout.
Useful as an offline diagnostic when no MQTT broker is available.

```bash
uv run python -m zero_hull_temperature read-skip-mqtt \
  --modbus-host <host> --modbus-port 502
```

#### `stub` — Run a local Modbus/MQTT stub for testing

Starts a Modbus TCP server pre-loaded with a fixed temperature value, and **subscribes** to MQTT for relay activation commands. The Modbus server only starts serving after it receives a truthy `HullTemperatureMeasurementOn` message. Useful for integration testing without physical hardware.

```bash
uv run python -m zero_hull_temperature stub \
  --modbus-host localhost --modbus-port 502 \
  --mqtt-host <host> --mqtt-port 1883 \
  --temperature 21.5
```

| Option | Description | Default |
|---|---|---|
| `--temperature` | Temperature value served by the stub (°C) | `20.0` |
| `--seconds` | How long to run (`-1` = indefinitely) | `-1` |

#### `print-schema` — Print the MQTT output JSON schema

```bash
uv run python -m zero_hull_temperature print-schema
```

#### `generate-asyncapi` — Write the AsyncAPI spec to a file

```bash
uv run python -m zero_hull_temperature generate-asyncapi ../specs/hull-temperature.json
```

## MQTT Output Format

Temperatures are published as a JSON object:

```
{
  "temperatures": {
    "DV1": 12.3,
    "DV2": 11.8,
    "...": "..."
  },
  "TimeStamp": "2026-10-13T09:30:00Z"
}
```

`TimeStamp` is the time of the Modbus read (ISO 8601, UTC). Vector uses it as the
event time, so readings replayed after a broker outage land at their real time.
Readings whose publish fails are buffered (about 5 minutes' worth) and replayed
in order once the broker accepts again; the oldest are dropped when the buffer
is full.

## Development

```bash
uv sync --locked --group test       # test dependencies only
uv sync --locked --group dev --group test   # test + linting/type-checking
uv run pytest
uv run ruff check
uv run pyrefly check
```

> Tests require a running MQTT broker on `localhost:1883`. The Modbus server is spun up in-process on port `11502`.