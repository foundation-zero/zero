# Zero THRS Control

## Development

Copy .env.example to .env and modify if appropriate:

```bash
cp .env.example .env
```

Install dependencies:

```bash
uv sync --locked
```

## FMU

To compile an FMU with FMPy, run:

```bash
just compile_fmu src/thrs/simulation/models/Thruster_Module_V19.fmu
```

Replace the FMU path with the file you want to compile.

The recipe sets `CFLAGS="-std=gnu17 -include unistd.h"` automatically.

## Lockstep

Run the lockstep with:

```bash
just run_lockstep
```
It runs the mode `thrs` by default. To run another, run `just run_lockstep <mode>`, where `<mode>` is one of: `thrusters`, `pvt`, `pcm`, `consumers`, `adsorption`, `drives`, `dc`, `high_temperature`, `dhw` or `thrs`. `high_temperature` and `thrs` run several modules together.

Simulation and control tick in memory. While the simulation runs or steps, its latest tick and its status go out over MQTT once per second of wall-clock time, whatever the playback rate, and once more when it pauses. Set another interval with `--publish-interval-seconds` or `PUBLISH_INTERVAL_SECONDS`.

## Control

Run the control with:

```bash
just run_control
```
It runs the mode `thrs` by default. To run another, run `just run_control <mode>`, with one of the modes under [Lockstep](#lockstep).

## Persistence

`control` and `lockstep` restore each module's config from Postgres on startup and persist changes back to it.

`MODULE_PERSISTENCE` enables/disables persistence (default `true` on the CLI, `false` in `.env.example`/docker-compose). To disable it, run:

```bash
MODULE_PERSISTENCE=false just run_control
```

`ALLOW_BOOT_WITHOUT_PERSISTENCE_HAVING_ACTIVE_POSTGRES` controls whether to boot anyway when Postgres is unreachable at startup, instead of refusing to start (default `false`). To allow it, run:

```bash
ALLOW_BOOT_WITHOUT_PERSISTENCE_HAVING_ACTIVE_POSTGRES=true just run_control
```

## Simulator

Run the simulator with:

```bash
just run_simulation
```

It runs the mode `thrs` by default. To run another, run `just run_simulation <mode>`, with one of the modes under [Lockstep](#lockstep).

The UI is located in [zero-ui](../zero-ui) at [http://localhost:5173/thrs/hmi](http://localhost:5173/thrs/hmi).

## Installation

Install dependencies on macOS:

```bash
brew install graphviz
uv sync --locked
```
