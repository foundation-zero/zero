# Zero Code Style

> Tooling configuration is the source of truth for mechanically enforced rules.
> Everything else here is convention. Follow it, or have a reason not to.

---

## 1. Quick Reference

### Python

```
Package:  snake_case, uv, hatch-vcs
Types:    pydantic BaseModel/BaseSettings, 3.12+ generics (list[T] not List[T])
Checker:  pyrefly, [tool.pyrefly] in pyproject.toml, # pyrefly: ignore[<kind>]
Async:    asyncio.TaskGroup, aiomqtt, @asynccontextmanager
Log:      zero-logging setup_logging(): JSON lines on stdout, structlog, values in fields (5.6), LOG_LEVEL, LOG_FORMAT
Testing:  pytest + pytest-asyncio, asyncio_mode=auto, function loop scope
Coverage: pytest-cov, branch=true, [tool.coverage] in pyproject.toml
CLI:      pydantic-settings (CliApp), not argparse/click
Idioms:   comprehensions > loops, f-strings, pathlib, MqttTopic not MQTTTopic
```

### TypeScript/Vue

```
Format:   oxfmt, 100ch, double quotes, semicolons, trailing commas, single attr/line
Sorted:   imports and Tailwind classes, by oxfmt
Vue:      <script setup lang="ts"> → <template> → <style>
Stores:   Pinia setup-function syntax
Styles:   Tailwind utilities + cn() for merging
Testing:  Vitest, *.spec.ts (unit), *.integration.spec.ts (API), msw for mocks
Coverage: @vitest/coverage-v8, include src/**, Cobertura in CI
Idioms:   arrow fns, const > let, ?./??, map/filter over for, backticks, as T
Barrels:  index.ts only re-exports; {name}.types.ts, {name}.consts.ts, {name}.utils.ts
```

### Rust

```
Errors:   anyhow for applications, thiserror for libraries
Derives:  serde::Deserialize, Debug, Clone, clap::Parser
Async:    JoinSet, Arc<T>, log-and-continue on errors
Testing:  #[cfg(test)] inline modules, unwrap() only in tests
Coverage: cargo-llvm-cov (lines), llvm-tools-preview in rust-toolchain.toml
Log:      tracing-subscriber JSON on stdout, tracing macros, values in fields (5.6), RUST_LOG, LOG_FORMAT
Config:   config crate (env vars) + dotenvy
Idioms:   match/if let, ? everywhere, /// docs on all public API
```

## 2. Python

### 2.1 Package Management

| Rule | Convention |
|------|------------|
| Build system | uv. `hatch-vcs` for versioning from git tags. |
| Versioning | `hatch-vcs` from git tags (via `[tool.hatch.version] source = "vcs"`). All packages keep `dynamic = ["version"]` and fallback `0.0.0` in pyproject. |
| Python version | Each service specifies its own in `pyproject.toml`. Most require `>=3.15.1,<4.0`; `zero-loads-app` and `zero-thrs-control` cap at `<3.16`. Dockerfiles (uv builder and runtime), CI `setup-python` and `requires-python` move together. |

### 2.2 Naming

Semantic names are preferred over generic names like "list" or "result".
```python
# Good
clothing = ["shirt", "trousers", "socks"]
# Bad
items = ["shirt", "trousers", "socks"]
```

It's preferable to lean on context to keep variable names short as long as it stays unambiguous.
```python
# Good
# in clothing.py
class Wardrobe:
    def hang(self, article: Article):
        self._rod_articles.append(article)

# Bad
# in clothing.py
class ClothingWardrobe:
  def hang_clothing_article(self, clothing_article: ClothingArticle):
    self._clothing_rod_articles.append(clothing_article)

# Good
shelf_articles = ["shirt"]
rod_articles = ["trousers"]
all_articles = shelf_articles + rod_articles

# Bad
articles = ["shirt"]
articles.append("trousers")
```

Do not introduce new abbreviations. Do not abbreviate if it introduces ambiguity.
```python
# Good
shelf_articles = ["shirt"]

# Bad
s_articles = ["shirt"]

# Good
delay_ms = 500 # ms is an established abbreviation

# Bad
stock_ms = 20 # Unclear between milliseconds and MicroSoft
```

- **Packages**: `snake_case` — `zero_termodinamica`, `domestic_control`, `zero_hull_temperature`.
- **Project names** (in `pyproject.toml`): vary. Some use the `zero-` prefix (`zero-termodinamica`),
  some omit it (`thrs`, `domestic-control`, `loads`, `generator`). Prefer the
  `zero-` prefix for new projects.
- **Modules**: `snake_case.py`.
- **Classes**: `PascalCase`.
- **Functions and methods**: `snake_case`.
- **Accuracy**: a name says what the thing currently holds or does — a test name states
  what it asserts, an env var or regex names what it carries.
- **Module internals**: prefix constants and helpers used only inside their module with `_`.
- **Acronyms**: capitalize like regular words — `MqttTopic` not `MQTTTopic`, `PcanClient` not `PCANClient`.
- **MQTT / data fields**: JSON field names are lowercase and non-abbreviated.
  Topic segments are lower case, dasherized (kebab-case).

### 2.3 Type Annotations

- Use Python 3.12+ generics: `list[T]`, `dict[K, V]`, `tuple[X, Y]`.
  Avoid `typing.List`, `typing.Dict`, `typing.Tuple`.
- Pydantic `BaseModel` or `BaseSettings` is the standard data container.
  Avoid `dataclasses` in production code.
- Standard `SettingsConfigDict`:
  ```python
  model_config = SettingsConfigDict(
      env_file=".env",
      env_file_encoding="utf-8",
      extra="allow",
      env_nested_delimiter="__",
  )
  ```
- Use `Annotated` for Pydantic fields that need extra metadata.
- Type-check with [pyrefly](https://pyrefly.org) at its strict preset: `pyrefly~=<version>`
  in the `dev` group and a `[tool.pyrefly]` section in `pyproject.toml` that checks the whole
  project, with any further rules in its `[tool.pyrefly.errors]`:
  ```toml
  [tool.pyrefly]
  project-includes = ["**/*.py*", "**/*.ipynb"]
  type-ignore-unknown-tag-behavior = "no-effect"
  preset = "strict"
  ```
- Silence an error you can't fix with `# pyrefly: ignore[<kind>]` on its line, naming the
  error kind (e.g. `# pyrefly: ignore[bad-argument-type]`).
  `pyrefly suppress --comment-location same-line` writes them and
  `pyrefly suppress --remove-unused` drops the ones no longer needed. Not `# type: ignore` or
  `# pyright: ignore` (with `no-effect`, a `# type: ignore[...]` with a mypy or pyright code
  silences nothing), and no baseline file.

### 2.4 Logging

Every service calls `setup_logging()` from [zero-logging](packages/py/zero-logging) at start,
before it reads its settings. Every record then goes to stdout as one JSON line
(`timestamp`, `level`, `logger`, `message`, ...), or as a readable line on a terminal; `LOG_LEVEL`
and `LOG_FORMAT` set the level and format.

- uvicorn starts with `log_config=None`, and FastStream brokers and apps get
  `logger=logging.getLogger(f"{__name__}.faststream")`, so their records reach the same handler.
  Not `faststream` or a name under it: their records end at FastStream's own text handler and
  never reach ours.
- An app that uvicorn imports calls `setup_logging()` again in an app factory (`factory=True`),
  not on import. That sets it up in the process that serves, also when uvicorn reloads, after
  imports that set their own exception hooks (strawberry does), and leaves importing the module,
  as tests do, free of side effects. With `--reload`, a settings error on that import still
  prints as plain text.
- In docker compose, each service sets `LOG_FORMAT: ${LOG_FORMAT:-text}`, and its justfile
  `export LOG_FORMAT := env("LOG_FORMAT", "text")`, so local containers and the just recipes, also
  in CI, print readable lines.
- Use structlog's typed logger per module, stored as `logger`. `structlog.get_logger()` is
  typed `Any`; this one is the `BoundLogger` that `setup_logging()` configures:
  ```python
  import structlog
  logger = structlog.stdlib.get_logger(__name__)
  logger.info("Mode switched", module="pvt", mode="automatic")
  ```
- Values go into fields named as in [5.6](#56-log-fields), the message stays fixed text, without
  f-strings or `%`-arguments (ruff `G004` is on):
  `logger.warning("Publish failed, retrying", topic=topic, error=str(e))`.
  - An exception logged at error level carries its traceback: `logger.exception()` in the
    `except` block, `exc_info=e` outside it. The traceback lands in the `exception` field.
  - Below error level, log a traceback only when it helps find the cause, as for an exception
    caught by a broad `except Exception`: `exc_info=e`. An expected failure (a broker that is
    down, a timeout, a stored config that no longer validates) gets just its text,
    `error=str(e)`, or `error=repr(e)` when the text can be empty (`TimeoutError()`).
  - Values are JSON: numbers, bools, strings, `None`, a `StrEnum`, lists and dicts of those; a
    path as `str(path)`, a pydantic model as `model.model_dump(mode="json")`.
  - A duration goes in as seconds: `backoff_s=backoff.total_seconds()`.
- Tests check a log event with `structlog.testing.capture_logs()`, on its `event`, `log_level`
  and fields, not with `caplog` on its text. An exception passed as exc_info is in `exc_info`.
  Calls on a stdlib `logging.getLogger(__name__)` logger go through the same handler and format,
  until each service moves to structlog.
- Pytest `log_format` is `%(asctime)s.%(msecs)03d | %(levelname)-8s | %(message)s`.
- Pytest `log_level` is `DEBUG`.

### 2.5 Testing (pytest)

- **Markers**: `io`, `mqtt`, `slow`
- **Unit/integration split**: `tests/unit/` and `tests/integration/` where present
- **Coverage**: `pytest-cov` in the `test` group. `just test` runs
  `pytest --cov --cov-report=term-missing:skip-covered`; CI adds `--cov-report=xml`
  (and `--cov-append` on every test step after the first). Configure it in
  `pyproject.toml`, not in `addopts`:

```toml
[tool.coverage.run]
source = ["src"]  # the package directory for flat layouts
branch = true

[tool.coverage.report]
exclude_also = [
    "if TYPE_CHECKING:",
    'if __name__ == "__main__":',
    "@overload",
    "raise NotImplementedError",
    '^\s*\.\.\.$',
]
```

- `# pragma: no cover` only with a comment explaining why the code can't be tested.

### 2.6 Dependency Groups

Projects use three scopes:

| Scope | Purpose | Key packages |
|-------|---------|-------------|
| `dependencies` (top-level) | Runtime | aiomqtt, pydantic-settings, fastapi, strawberry-graphql |
| `[dependency-groups] dev` | Development | ruff, pyrefly, python-dotenv, Jupyter |
| `[dependency-groups] test` | Testing (optional) | pytest, pytest-asyncio, httpx, pytest-mock |

### 2.7 Idioms & Comment Style

**Comprehensions:** Prefer comprehensions over `map`/`filter`. If a comprehension
gets unwieldy, split into intermediate variables rather than falling back to a
stateful loop.

```python
[controller.enabled() for controller in self._valve_controllers]
{name: getattr(module, name) for name in names}

# If complex, split:
base = {name: getattr(module, name) for name in names}
extra = {k: v for k, v in computed.items() if v is not None}
merged = base | extra
```

- `any()` / `all()` / `sum()` take generator expressions.
- A comprehension signals a result is being built. Pure side effects can use a loop.

**First match:** `next((x for x in xs if pred(x)), None)` to find the first
matching item, rather than a `for` loop with an early `return`.

**Tuple destructuring:** `a, b = result` rather than `result[0]`, `result[1]`.

**Context managers:** `async with` is the standard. `@asynccontextmanager` for
resource factories. Use `contextmanager` to hide setup/teardown at call sites.

**Pattern matching (`match`/`case`):** Use where it improves readability over
`if`/`elif` chains.
- Use `assert_never()` for exhaustiveness checking in match statements.

**Walrus operator (`:=`):** Use sparingly in conditionals:
`if (result := self.result()) and condition(result):`.

**String formatting:** f-strings. Avoid `str.format()` and `%`-formatting. Not in log calls:
context goes into fields (§2.4).

**Concurrent tasks**:
- Use `asyncio.TaskGroup` for structured concurrency. Avoid `asyncio.gather`.

**Path handling:** `pathlib.Path` over `os.path`.

**Enums:** `enum.Enum` or `StrEnum` for finite value sets.

**Private fields:** Avoid accessing `_prefixed` attributes from outside the class.
Use `@property` or a named getter.

**Functional boundaries:** Prefer callables over dict-lookup dispatch.

**`print`:** For CLI output. Use `structlog.stdlib.get_logger(__name__)` for runtime messages.

**`assert`:** Not in production code — `python -O` strips assertions, turning a
guard into a silent no-op. Raise an explicit exception (or validate via pydantic).
`assert` belongs only in tests.

**Comments:**

- Comments explain *why*, not *what*.
- Skip comments that restate the code — a reader knows what `apt-get install` does.
- Avoid long comments.
- Avoid comments with irrelevant design decisions.
- If a comment raises more questions than it answers, rewrite or remove it.
- Don't commit an assistant's narration of its own reasoning or changes; that
  belongs in the PR, not the source.
- Comments, docstrings and READMEs match the current code: the values and behavior they
  state are the ones the code has, without dates or history.
- Document model fields with `Field(description=...)` rather than a comment above them.
- `# TODO:` is the convention for deferred work. Other markers (`FIXME`, `HACK`,
  `XXX`) are not used.

**Tests:**

- Use `nullcontext` from `contextlib` to make "does not raise" explicit in parametrized tests.
- Wait on an observable signal (a log line, a ready endpoint) instead of retrying on any
  exception, and assert the exact error text.

### 2.8 CLIs

Build CLIs on `pydantic-settings` (`CliApp` / `BaseSettings` CLI support), not
`argparse` or `click` — one settings model backs both env vars and CLI flags.
Keep the no-argument invocation running the service, so container entrypoints
work without passing a subcommand.

---

## 3. TypeScript & Vue (`zero-ui/`)

### 3.1 Path Aliases

| Alias | Resolves to |
|-------|------------|
| `@/` | `src/` |
| `@env` | `src/settings/index.ts` |
| `@common/*` | `src/modules/common/*` |
| `@tests/*` | `tests/*` |
| `@components/*` | `src/components/ui/*` |
| `@modules/*` | `src/modules/*` |

> The root `tsconfig.json` and `vitest.config.ts` define `@modules/*` as
> `src/components/modules/` and `@env` as a directory. The aliases above are
> the intended targets; these inconsistencies should be resolved.

### 3.2 Vue SFC Structure

Every `.vue` file follows this order:

1. `<script setup lang="ts">`
2. `<template>`
3. `<style>` (rare; Tailwind handles styling)

```vue
<script setup lang="ts">
import { computed } from "vue";
import { cn } from "@common/lib/utils";

const props = defineProps<{ class?: string }>();
</script>

<template>
  <div :class="cn('flex flex-col gap-4', props.class)">
    <slot />
  </div>
</template>
```

- Components are `PascalCase`, multi-word, in a directory with `index.ts` barrel export.
- `defineProps` uses the type-only generic syntax: `defineProps<{ ... }>()`.
- Use `cn()` from `@common/lib/utils` when a component accepts a `class` prop.

### 3.3 Module Organization

Feature modules live under `src/modules/<name>/`:

```
modules/<name>/
  router/          # Route records, guards
  stores/          # Pinia stores
  views/           # Page-level SFCs
  components/      # Module-local components
  graphql/         # urql client, queries, schema
  types/           # Module-level types
  lib/             # Constants, helpers
  layouts/         # Layout components
  mimics/          # Mimic diagram providers (thrapp only)
  tests/           # Integration tests
```

#### Barrel files

An `index.ts` barrel only re-exports. Everything else lives next to it in a file named after its directory:

- `{name}.types.ts` — types and interfaces.
- `{name}.consts.ts` — constants and enums.
- `{name}.utils.ts` — functions, composables and contexts.

```ts
// Good: modules/thrapp/mimics/components/pump/index.ts
export { default as Pump } from "./Pump.vue";
export * from "./pump.consts";
export * from "./pump.types";

// Bad: declarations in the barrel
export const PUMP_WIDTH = 54;
```

Barrels, consts and types files are excluded from coverage. ESLint warns about anything other than re-exports in an `index.ts`. Generated shadcn components (`components/ui/`), the mimic data aggregates (`mimics/data/<module>/`) and route records (`router/`, excluded from coverage as a whole) are exempt.

Shared code in `modules/common/`:

- `lib/utils.ts` — `cn()`, `useDemoValues`, `useSafeRange`, `useAutoFocus`.
- `types/index.ts` — `Stamped<T>`, `ChartDataType`, `TimeSeriesData`.

### 3.4 Pinia Stores

Use setup-function syntax.

```ts
export const useAutomationStore = defineStore("automation", () => {
  const active = ref(false);
  return { active };
});
```

Name store files after their domain: `stores/thrs.ts`, `stores/auth.ts`.

### 3.5 GraphQL (urql)

- Each module has its own urql `Client` in `graphql/client.ts`.
- Queries and mutations are raw template strings:
  ```ts
  const MUTATE_CONTROL = gql`
    mutation setControlValue($input: SetControlInput!) {
      setControl(input: $input) { success }
    }
  `;
  ```
- Subscriptions use `graphql-ws` transport.

### 3.6 Routing

- The root router (`src/router.ts`) aggregates routes from each enabled module.
- `VITE_INCLUDE_APPS` gates which modules are active.
- Load layouts dynamically: `<component :is="$route.meta.layout" />`.
- Use async `() => import(...)` for views and layouts.

### 3.7 Testing (Vitest)

| Suite | Convention |
|-------|------------|
| Unit | `*.spec.ts`, co-located with source. Mock with `msw` and `@pinia/testing`. |
| API integration | `**/api.integration.spec.ts` in `tests/`. Use real `urql` clients. |

Config: `globals: true`, `environment: "jsdom"`, `clearMocks: true`.

**Coverage:** `@vitest/coverage-v8`. `include: ["**/*.{ts,vue}"]` (relative to `src/`) so
untested files count; exclude specs, `*.d.ts`, `components/ui/**` (shadcn copies) and
generated GraphQL code. Each suite writes to its own `coverage/<suite>/` directory; CI adds
`--coverage.reporter=cobertura`.

### 3.8 Idioms & Comment Style

- **Arrow functions** as the default. Function declarations for exported utilities.
- **`const`** is the default. `let` for mutable closed-over state.
- **Optional chaining + nullish coalescing** together:
  `props.thresholds?.toSorted((a, b) => a - b) ?? []`.
- **Array methods** (`map`/`filter`/`reduce`/`some`/`every`) over raw `for` loops.
  `for` loops are fine when iteration needs complex control flow.
- **Template literals** (backticks) for string interpolation. Avoid `+` concatenation.
- **Type assertions**: `as T`. Avoid angle-bracket `<T>`.
- **Enums**: Prefer `const object` or `as const` array with derived union types.
  GraphQL codegen output is the exception — generated `enum` is fine.
- **Destructuring**: Object destructuring is universal. Array destructuring is occasional.
- **`async`/`await`** for async operations. Avoid `.then()` chains.
- **Lodash** utilities are available: `minBy`, `maxBy`, `sumBy`, `groupBy`.
- **`useTemplateRef`** is the preferred Vue 3 way to reference DOM elements.
- **Extract reusable types** — `ActualAndSetpoint<T>` rather than repeatedly
  inlining `actualX | xSetpoint`.

**Comments:**

- `//` comments explain *why*, not *what*.
- `/** JSDoc */` is used in generated code and for component descriptions.
- `TODO` is the only marker convention. Avoid `FIXME`, `HACK`, `XXX`, `OPTIMIZE`.
- A disable comment names the linter that runs the rule:
  `// oxlint-disable-next-line typescript/no-explicit-any` for a rule in `.oxlintrc.json`,
  `<!-- eslint-disable vue/no-v-html -->` for one only ESLint runs. ESLint reports an
  `eslint-disable` for a rule oxlint runs as unused, and `pnpm lint:fix` removes it.

---

## 4. Rust (`zero-fiber-optics/`)

### 4.1 Crate Setup

- Binary crate. Flat module structure (`src/*.rs`). Declare modules with
  `mod name;` in `main.rs`.

### 4.2 Error Handling

- **anyhow** for application-level errors. Functions return `anyhow::Result<T>`.
- `.context()` / `.with_context()` for error enrichment.
- `bail!()` for early validation failures.
- `nom::IResult` in parser code, converted to `String` at the adapter boundary.
- `thiserror` is for libraries; the monorepo uses `anyhow` for applications.

### 4.3 Derive Macros

- `serde::Deserialize` on all config types, with `#[serde(rename_all = "camelCase")]`.
- `clap::Parser` + `clap::Subcommand` on CLI structs.
- `Debug, Clone` on all data structs.

### 4.4 Async (tokio)

- `#[tokio::main]` entry point (multi-threaded runtime).
- `tokio::task::JoinSet` to manage spawned handles — drain with `join_next()`.
- `Arc<T>` for shared state across tasks.
- Error recovery: log and continue on non-fatal errors; sleep 500ms on UDP recv error.

### 4.5 Testing

- **Inline `#[cfg(test)] mod tests`** in every file with business logic.
- Helper constructors at test-module level to reduce boilerplate.
- `#[should_panic]` for expected panics.
- Literal byte arrays for parser test input.
- **Coverage**: `just test` runs `cargo llvm-cov --locked` (install it locally with
  `cargo install cargo-llvm-cov`; crates without a `rust-toolchain.toml` also need
  `rustup component add llvm-tools-preview` once), so test filters go after `--`:
  `just test -- name`.
  Add `llvm-tools-preview` to `rust-toolchain.toml`, or to the `setup-rust-toolchain`
  components in CI for crates without one. Line coverage only: branch coverage needs
  nightly. `#[cfg(test)]` modules are excluded automatically.

### 4.6 Logging

Each service's `main` calls its `setup_logging()` right after `dotenvy::dotenv().ok()`: a
tracing-subscriber `fmt()` subscriber, written out in `main.rs`. Every event, ours and those
of `log`-based crates, then goes to stdout as one JSON line (`timestamp`, `level`, `target`,
`message`, then the event's fields), or as a readable line on a terminal.

- `RUST_LOG` sets the level and per-crate filters (`info,rumqttc=warn`); unset, it is `info`.
  An invalid value stops the start.
- `LOG_FORMAT` is `json` or `text`; unset, it is text on a terminal and JSON otherwise.
  In docker compose each service sets `LOG_FORMAT: ${LOG_FORMAT:-text}`, and its justfile
  `export LOG_FORMAT := env("LOG_FORMAT", "text")`.
- Log with the `tracing` macros (`use tracing::{info, warn};`), not `log`'s. The JSON format
  drops the fields of `log` calls and adds `log.*` fields of its own.
- Values go into fields named as in [5.6](#56-log-fields), the message stays fixed text:
  `warn!(topic, error = %e, "Publish failed")`.
  - Numbers, bools and strings go in bare, as shorthand when the variable has the field's name.
  - `%` for a value shown by its `Display` (an address, `file = %path.display()`), `?` only
    where `Debug` is the readable form (an `Option`, a list): on a string it adds a second pair
    of quotes.
  - A `Duration` goes in as seconds: `backoff_s = backoff.as_secs_f64()`.
  - An error is `error = %e`; an `anyhow::Error` is `error = %format_args!("{e:#}")`, so its
    causes come along.
  - The text format doesn't quote `%` values, so those that may hold spaces (a file name, an
    error) go after the others, and `error` last of all.
- No `println!`/`eprintln!` (clippy `print_stdout`/`print_stderr`): stdout carries the log
  lines. A command that produces an artifact (a spec, a schema) writes it to a file it is
  given; a diagnostic command (battery-cells' `dissect`) logs what it finds.
- `main` logs the error that stops it as `"Stopped on error"` with an `error` field and returns
  `ExitCode::FAILURE`, and `setup_logging()` sets a panic hook that logs `"Panicked"` with a
  `panic` field (and a `backtrace` field when `RUST_BACKTRACE` asks for one), so the reason a
  process stops reaches the logs as an error line too.

### 4.7 Configuration

- Application config: `config` crate with environment variable source.
  Defaults: `mqtt_host=localhost`, `mqtt_port=1883`, `mqtt_prefix=telemetry`.
- `.env` files supported via `dotenvy`.
### 4.8 Naming

- Standard Rust: `snake_case` for functions/variables, `CamelCase` for types.

### 4.9 Idioms & Comment Style

- **`match`** for exhaustive discrimination (parser dispatch, CLI commands, errors).
- **`if let`** for single-pattern matches (error-only branches, optional destructuring).
- **`while let`** for stream consumption and JoinSet draining.
- **`let`-`else`** for early returns on missing required values (rare).
- **Iterator chains** (`.map()`/`.filter()`/`.collect()`) and `for` loops are both
  standard. `try_fold` for fallible accumulation.
- **`?` operator** is ubiquitous. Couple with `.context()` for error enrichment.
- **`unwrap()`** only in `#[cfg(test)]`. Production code uses `unwrap_or()`,
  `unwrap_or_else()`, or `?`.

**Comments:**

- `///` doc comments on every public function, struct, and enum.
  Private functions can skip doc comments.
- `//` line comments are sparse — use for non-obvious logic.
- No `//!` module-level doc comments.
- No `TODO`, `FIXME`, or `HACK`. No `/* ... */` block comments.

---

## 5. Cross-Cutting Infrastructure

### 5.1 Docker

Every service has a `Dockerfile` in its project directory.

**Service profiles** (`docker-compose.yml`):

| Profile | Services |
|---------|----------|
| `zero` | vernemq, postgres, hasura, hass |
| `data` | data-gen, grafana |
| `data-collection` | vector-atpx, vector-process, greptimedb |
| `domestic` | domestic-control-api, domestic-control-control, domestic-control-stub |
| `loads` | loads-api, loads-sail-system-sensors-stub |
| `loads-dev` | loads-conditions-stub |
| `thrs` | mqtt-graphql, thrs-control-thrusters |
| `thrs-extra` | thrs-control-{high_temperature,pvt,pcm,consumers,dhw} |

> `hasura` and `hass` are also in the `domestic` profile.

- Every chart needs a `values.schema.json` for validation.
- Every file ends with a newline.
- Default to production values; override per-environment in deployment config.
- Strip boilerplate comments from `values.yaml`, `Chart.yaml`, and CI workflow files.

### 5.2 Task Runner (just)

`just` for development commands. Standard recipe pattern:

```just
check: lint type_check test
lint:
    uv run ruff check
type_check:
    uv run pyrefly check
test *args:
    uv run pytest {{ args }}
```

### 5.3 Environment Variables

- Root `.env.example` defines shared variables: `PG_USER`, `PG_PASSWORD`, `PG_DB`,
  `JWT_SECRET`, `HOME_ASSISTANT_TOKEN`.
- Each service may have its own `.env.example`.
- Vite loads `VITE_*` prefixed variables.
- Python loads via `pydantic-settings` with `env_file=".env"`.

### 5.4 CI (GitHub Actions)

**Triggers:** `pull_request` + `push` to `main` (path-filtered per project) +
`release` (type `released`).

**Standard pipeline:**

```
test (lint → type-check → unit test → integration test)
  → docker-push (GCP Workload Identity → Artifact Registry)
```

| Language | Pipeline |
|----------|----------|
| Python | `uv sync --locked` → `ruff check` + `ruff format --check` → `pyrefly check` → `pytest` (unit, then integration against `docker compose` services) |
| Rust | `setup-rust-toolchain` (clippy, rustfmt, llvm-tools-preview) → `cargo fmt --check` + `cargo clippy --locked` → `cargo llvm-cov --locked --cobertura` |
| TypeScript | `pnpm install` → `pnpm lint` (oxfmt, then oxlint + ESLint, no warnings) → `pnpm lint:design` (no hard-coded colours or sizes) → `pnpm test:unit` → `docker compose` services → `pnpm test:api` → `pnpm exec playwright test` → Cloudflare Pages deploy |

**Coverage:** the `test` job writes Cobertura XML and uploads it as the
`coverage-<project>` artifact (`retention-days: 90`). A separate `coverage` job (`needs:
test`, `actions: read`, `pull-requests: write`) downloads it and runs
`./.github/actions/coverage-report`, which posts a sticky PR comment and fails when changed
lines are under the `fail-under` input (default 80%; projects below that start at their
coverage when this was introduced, rounded down) or total line coverage drops more than
0.1 points below the latest main artifact. It is not a required check, and deploy jobs never
depend on it.

**Docker tagging:** Python projects use `uvx hatch version` (via `hatch-vcs`
from git tags). Rust uses `Cargo.toml` version + short SHA. CI apps use
`docker/metadata-action` (semver + sha).
Builds of a version with a suffix (anything but a release `X.Y.Z`) also get a
`dev-<version>` tag; Artifact Registry expires those (cleanup policy in
foundation-zero/gcp-common).

**Docker images:** Workflows delegate to the reusable `job_docker_push.yaml` (only
`zero-data` keeps its own job for its second GHCR image).

**Helm charts:** Workflows delegate to the reusable `job_helm_push.yaml`.
Charts are pushed as OCI artifacts to GCP Artifact Registry.

**Artifact registry:** `europe-west1-docker.pkg.dev/common-449414/common/<image>`.
Multi-arch (`linux/amd64,linux/arm64`) for services, single-arch for frontend/infra.

### 5.5 Editor Integration

- `.vscode/settings.json` configures pytest for `zero-loads-app`.
- No repo-level `.editorconfig`. Configure tooling via editor extensions.

### 5.6 Log fields

Rust and Python services log JSON lines with the same field names, so one Loki query works
across services.

- The message is fixed text in sentence case, without a trailing `.` or `...`: what happened,
  and what the service does next when that matters (`"Channel without address skipped"`). The
  values go into fields, so every kind of event has one message to count by.
- Fields are snake_case and named after the thing they hold, not after a variable (`e`, `s`,
  `amt`, `name`).
- Numbers stay numbers. A duration is seconds as a number, named `<x>_s`.

| Field | Holds |
| --- | --- |
| `error` | the error's text as a string, its causes included where the language gives them |
| `exception` | a traceback: Python's `exc_info`, as `logger.exception()` writes it |
| `topic` | an MQTT topic, in full |
| `port` | a UDP or TCP port number |
| `address` | an address the service listens on |
| `source` | the address a datagram came from |
| `broker` | the MQTT broker, `host:port` |
| `file` | a file on disk |
| `path` | a URL or GraphQL path, not a file |
| `bytes` | a size in bytes; `expected_bytes` for the size it should have |
| `payload` | a message payload, as text |
| `signal` | a signal's name, `SIGTERM` |
| `attempt`, `client_id`, `username` | as named |

A counter keeps its own name (`received`, `dropped`); a domain noun keeps the service's word
for it (`pack`, `list_id`, `channel`).
