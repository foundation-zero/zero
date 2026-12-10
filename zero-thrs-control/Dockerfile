FROM ghcr.io/astral-sh/uv:python3.15-trixie-slim@sha256:682cab3e3566d89f7b5cd2a68866091549f7c314207a44f478b565f9871cfa5b AS builder
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
ENV UV_NO_DEFAULT_GROUPS=1
ENV UV_PYTHON_DOWNLOADS=0

RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates git && rm -rf /var/lib/apt/lists/*

# The build context is the repository root: pyproject.toml points at
# ../packages/py, which is /app/packages/py from the app directory.
WORKDIR /app/zero-thrs-control

# Install dependencies
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=zero-thrs-control/uv.lock,target=uv.lock \
    --mount=type=bind,source=zero-thrs-control/pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=packages/py,target=/app/packages/py \
    uv sync --locked --no-install-project --no-editable

# Copy the project
COPY zero-thrs-control/pyproject.toml zero-thrs-control/uv.lock zero-thrs-control/README.md ./
COPY zero-thrs-control/src ./src

# Sync the project
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=packages/py,target=/app/packages/py \
    uv sync --locked --no-editable

FROM python:3.15-slim-trixie@sha256:41ffdbb4535cfbbf0217721cee1e491b961b3e72f2bd53b5504317a11f3ad381 AS prod-base

ENV PYTHONDONTWRITEBYTECODE=1 \
  PYTHONUNBUFFERED=1

ENV VIRTUAL_ENV=/app/zero-thrs-control/.venv
ENV PATH="/app/zero-thrs-control/.venv/bin:$PATH"

RUN groupadd -g 1001 app && \
    useradd -r -u 1001 -g app app

COPY --chown=1001:1001 --from=builder ${VIRTUAL_ENV} ${VIRTUAL_ENV}

WORKDIR /app

FROM prod-base AS fmu_compile

RUN apt-get update && \
    apt-get install -y --no-install-recommends ca-certificates curl gnupg build-essential && \
    rm -rf /var/lib/apt/lists/*


FROM prod-base AS control
USER 1001
ENTRYPOINT [ "python", "-m", "thrs.cli"]
