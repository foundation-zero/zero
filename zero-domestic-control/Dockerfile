FROM ghcr.io/astral-sh/uv:python3.15-trixie-slim@sha256:682cab3e3566d89f7b5cd2a68866091549f7c314207a44f478b565f9871cfa5b AS builder
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
ENV UV_NO_DEV=1
ENV UV_PYTHON_DOWNLOADS=0

WORKDIR /app/zero-domestic-control

# Install dependencies. pyproject.toml points at ../packages/py, which is
# /app/packages/py from the app directory.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=zero-domestic-control/uv.lock,target=uv.lock \
    --mount=type=bind,source=zero-domestic-control/pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=packages/py,target=/app/packages/py \
    uv sync --locked --no-install-project --no-editable

# Copy the project
COPY zero-domestic-control/pyproject.toml zero-domestic-control/uv.lock zero-domestic-control/README.md ./
COPY zero-domestic-control/src ./src

# Sync the project
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=packages/py,target=/app/packages/py \
    uv sync --locked --no-editable

FROM python:3.15-slim-trixie@sha256:b70a7fb3e60ceaf202ec9643be7d05cfddd334840ec58c54cda64242d743e41d AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
  PYTHONUNBUFFERED=1

ENV VIRTUAL_ENV=/app/zero-domestic-control/.venv
ENV PATH="/app/zero-domestic-control/.venv/bin:$PATH"

RUN groupadd -g 1001 app && \
    useradd -r -u 1001 -g app app

COPY --chown=1001:1001 --from=builder ${VIRTUAL_ENV} ${VIRTUAL_ENV}

WORKDIR /app

USER 1001

ENTRYPOINT ["python", "-m", "domestic_control"]
