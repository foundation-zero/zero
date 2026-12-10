FROM ghcr.io/astral-sh/uv:python3.15-trixie-slim@sha256:5adee0041109ab30b5afbcef1c48d0b6a833365289434e95a404668d4d0a60ff AS builder
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
ENV UV_NO_DEV=1
ENV UV_PYTHON_DOWNLOADS=0

# The build context is the repository root; the venv stays at /app/.venv.
ENV UV_PROJECT_ENVIRONMENT=/app/.venv

WORKDIR /app/zero-data

# Install dependencies. pyproject.toml points at ../packages/py, which is /app/packages/py from here.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=zero-data/uv.lock,target=uv.lock \
    --mount=type=bind,source=zero-data/pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=packages/py,target=/app/packages/py \
    uv sync --locked --no-install-project --no-editable

# Copy the project
COPY zero-data/pyproject.toml zero-data/uv.lock zero-data/README.md ./
COPY zero-data/src ./src

# Sync the project
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=packages/py,target=/app/packages/py \
    uv sync --locked --no-editable

FROM python:3.15-slim-trixie@sha256:41ffdbb4535cfbbf0217721cee1e491b961b3e72f2bd53b5504317a11f3ad381 AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
  PYTHONUNBUFFERED=1

ENV VIRTUAL_ENV=/app/.venv
ENV PATH="/app/.venv/bin:$PATH"

COPY --from=builder ${VIRTUAL_ENV} ${VIRTUAL_ENV}

WORKDIR /app

COPY zero-data/io_lists/ ./io_lists/
