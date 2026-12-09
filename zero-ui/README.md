# Zero UI

This repository currently includes the frontend for the Zero Domestic Control application, which will extend into the Zero Energy Manager in the (near) future.

## Recommended IDE Setup

[VSCode](https://code.visualstudio.com/) + [Volar](https://marketplace.visualstudio.com/items?itemName=Vue.volar) (and disable Vetur). See `.vscode/extensions.json` for recommended plugins.

## Prerequisites

- NodeJS 22.x LTS (or newer)
- PNPM 12.x (or newer)

## Project Setup

### (optional) Enable corepack

The use of corepack is optional, however it enforces the use of a specific package manager version for this repository.

```sh
corepack enable
```

```sh
pnpm install
```

### Compile and Hot-Reload for Development

```sh
pnpm run dev
```

Generate a JWT in domestic control and then go to [http://localhost:5173/auth?token=<token>]()

### Type-Check, Compile and Minify for Production

```sh
pnpm run build
```

### Run Unit Tests with [Vitest](https://vitest.dev/)

```sh
pnpm run test:unit
```

### Run Integration Tests with [Playwright](https://playwright.dev)

Integration tests are run against a hosted version on a webserver, so make sure the local (dev) version is running.

```sh
# Runs the end-to-end tests.
pnpm exec playwright test

# Starts the interactive UI mode.
pnpm exec playwright test --ui

# Runs the tests only on Desktop Chrome.
pnpm exec playwright test --project=chromium

# Runs the tests in a specific file.
pnpm exec playwright test example

# Runs the tests in debug mode.
pnpm exec playwright test --debug

# Auto generate tests with Codegen.
pnpm exec playwright codegen
```

### Format with [oxfmt](https://oxc.rs/docs/guide/usage/formatter) and lint with [oxlint](https://oxc.rs/docs/guide/usage/linter) and [ESLint](https://eslint.org/)

```sh
pnpm run lint
```

### Put this in your `.env.local` for local backend

```sh
VITE_GRAPHQL_URL=/graphql
VITE_GRAPHQL_SERVER=http://localhost:8080/v1
VITE_GRAPHQL_TOKEN="{{INSERT API TOKEN HERE}}"
```

You can find or generate the token in the Zero Domestic Control repository:
https://github.com/foundation-zero/zero-domestic-control

## Development

### Adding new components

In this project we use the [shadcn-vue](https://www.shadcn-vue.com) component library. Use the following command to add a new UI component from shadcn to our own repository:

```sh
pnpm dlx shadcn-vue@latest add {{COMPONENT}}
```
