# Vector

This is the data ingest pipeline for the platform. [Vector](https://vector.dev)
reads messages from the MQTT broker, reshapes them, and writes them into
GreptimeDB (our time-series database). It is the bridge between "a device
published something" and "you can query it in Greptime".

Vector runs as two instances, each with its own config, so their resources
can be set separately and a failure in one does not stop the other:

| Instance | Config | Pipelines |
| ---------- | -------- | ----------- |
| `vector-process` | `config-process.yaml` | General MQTT, A+T NMEA |
| `vector-atpx` | `config-atpx.yaml` | A+T instrument bus |

Both run as services in `docker-compose.yml` (part of the `data-collection`
profile) and as Helm releases in the cluster, and share the `processing/` files
from this directory.

## How data flows

Vector's config has three parts: **sources** (where messages come from),
**transforms** (how they are reshaped), and **sinks** (where they go). Each
instance runs its own pipelines through it.

### `vector-process`

#### General MQTT → GreptimeDB

The main pipeline. It subscribes to the everyday topics (`marpower/#`,
`domestic/+`, `hull-temperature/...`, `termodinamica/#`, `sail-systems/#`,
`power-tags/#`, `fiber-optics/values`, `thrs/controller/#`), then runs each message
through the steps in `processing/filter_ignored.vrl` and `processing/process-*.vrl`:

| Step | File | What it does |
| ------ | ------ | -------------- |
| – | `filter_ignored.vrl` | Drops empty payloads, which hold no value (thrs-control sends them, and the MQTT GraphQL API reads them as clearing a topic), and the ignored topics, which aren't JSON. Neither reaches the dead letter queue. |
| 0 | `process_0_consts.vrl` | Lookup tables that map a topic to its Greptime table name. **Auto-generated** by `zero-data`. |
| 1 | `process_1_ingest.vrl` | Parses the JSON message while preserving its source metadata. |
| 2 | `process_2_table.vrl` | Picks the table name for this message from those lookups. |
| 3 | `process_3_flatten.vrl` | Flattens nested JSON into flat `a__b` keys. |
| 4 | `process_4_timestamp.vrl` | Finds the newest `*TimeStamp` field, or falls back to "now". |
| 5 | `process_5_spell_fix.vrl` | Normalises `TimeStamp` → `Timestamp` in key names. |
| 6 | `process_6_snakecase.vrl` | Converts all keys from `PascalCase` to `snake_case`. |
| 7 | `process_7_drop_nans.vrl` | Drops messages where the value is 'NaN'. Greptime can't deal with those values. |

The result lands in a per-domain table via the `greptimedb` sink.

The `greptimedb` sink keeps Vector's default unlimited retries on purpose. A
Greptime outage (connection refused, 5xx) is retried too, and the 4 GiB disk
buffer only helps if those retries outlast the outage. The one input Greptime
answers with a retried 500 is an unparseable `timestamp`. The general pipeline
never sends one: `timestamp` starts as the MQTT ingest time and step 4 only
replaces it with a `*TimeStamp` it can parse. A JSON-decoded NMEA payload
can carry its own `timestamp`, though, and reaches the dead letter queue
unchanged if routing fails. There the bad value moves to `original_timestamp`
and `timestamp` is set to ingestion time (`dropped_append_timestamp.vrl`).
Type mismatches, bad table names and timestamps outside Greptime's range
(roughly 1677–2262) answer 400, which Vector drops without retrying.

#### A+T NMEA 0183 → `atpx__nmea_*`

A+T also emits NMEA 0183 sentences. The standalone `zero-atpx-nmea` service
parses those into JSON and republishes them on `atpx/processed/nmea/<type>/<sender>`.
This pipeline (`atpx_nmea_route.vrl`) just reads the sentence `type`, derives the
table name `atpx__nmea_<type>`, and writes one row per sentence.

### `vector-atpx`

#### A+T (ATPX) instrument bus → `atpx_raw`

A+T's onboard instrument bus publishes one raw number per message on a topic
like `atpx/<field-id>/<source>`. This pipeline (`atpx_parse` transform) turns
each message into one row: it looks up the human-readable field name and sender
name (`atpx_0_consts.vrl`, also **auto-generated** by `zero-data`), then writes
`{topic, sender, field, value}` into a single `atpx_raw` table. A pivot view
builds the wide, per-domain shapes later.

It also republishes the rows of sender `atprocessor_0` back onto our own broker
under `atpx/processed/<field>/atprocessor_0`, for the conning page and the loads
app. That sender carries every field they read at about 3 % of the bus; the
other senders are only in `atpx_raw`.

Both sinks have their own 12 GiB disk buffer with `when_full: drop_newest`, so
an outage of Greptime or of our broker never holds up `atpx_parse` or the other
sink. A+T's broker can't keep a backlog for us, so blocking would lose the data
anyway. At ~6.4 MB/s the Greptime buffer covers about 30 min, the republish
buffer many hours; after that, new rows are dropped from the sink whose target
is down. The dead letter queue drops when its in-memory buffer is full for the
same reason. Both disk buffers live on the same volume, which must be larger
than their sum (24 GiB).

The topic it listens on is `${ATPX_MQTT_TOPIC}`. Locally that is `atpx_raw/+/+`
(so synthetic test data stays separate); in production the variable is unset and
defaults to A+T's real `atpx/+/+` bus.

## Directory layout

```
config-atpx.yaml         vector-atpx config: sources, transforms, sinks.
config-process.yaml      vector-process config: sources, transforms, sinks.
processing/              The VRL transform steps (see the tables above).
  process_0_consts.vrl   AUTO-GENERATED by zero-data (marpower/general lookups).
  atpx_0_consts.vrl      AUTO-GENERATED by zero-data (ATPX field + sender names).
  *.vrl                  Hand-written transform steps.
templates/               Helm templates that mount the configs + processing/ as ConfigMaps,
                         plus a checksum per instance that restarts Vector on a change.
Chart.yaml               Helm chart metadata.
tests/                   Golden-file test cases and expected output.
test*.sh                 Test runner scripts (see AGENTS.md).
```

> **Auto-generated files:** `process_0_consts.vrl` and `atpx_0_consts.vrl` are written by
> `zero-data` (see `zero-data/src/zero_data/vector_gen/`). Do not edit them by
> hand — regenerate them with `just generate-vector` in `zero-data` instead. zero-data's CI
> fails when they differ from what it generates.

## Running it locally

Vector needs the broker and Greptime to talk to. The easiest way to bring up the
whole ingest path, including the synthetic ATPX data generator, is:

```bash
docker compose up --build vector-atpx vector-process data-gen
```

Via `depends_on` this also starts `vernemq` (broker), `greptimedb`, and
`zero-atpx-nmea` — nothing else. `data-gen` publishes synthetic ATPX, Marpower,
and SailSystem traffic in the real message shapes, so the full path can be
exercised end-to-end without any real hardware.

Key environment variables (set in `docker-compose.yml`):

| Variable | Local default | Purpose |
| ---------- | --------------- | --------- |
| `MQTT_HOST` / `MQTT_PORT` | `vernemq` / `1883` | Main broker. |
| `ATPX_MQTT_HOST` / `ATPX_MQTT_PORT` | `vernemq` / `1883` | ATPX broker (real bus is `10.1.40.10` in prod). |
| `ATPX_MQTT_TOPIC` | `atpx_raw/+/+` | ATPX topic filter; unset in prod → `atpx/+/+`. |
| `GREPTIMEDB_HOST` / `GREPTIMEDB_PORT` | `greptimedb` / `4000` | Where rows are written. |
| `VECTOR_DANGEROUSLY_ALLOW_ENV_VAR_INTERPOLATION` | `true` | Lets Vector 0.57+ substitute the variables above into the config; the clusters set it too. |

## Checking that it works, and running the tests

See **[AGENTS.md](./AGENTS.md)** — it covers how to verify data is landing in
Greptime and how to run the golden-file tests in `tests/`.
