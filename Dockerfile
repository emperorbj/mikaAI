FROM python:3.12-slim-trixie

# Install uv by copying its binary from its official distroless image —
# no separate install step, no extra layer for a package manager we don't keep.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV UV_NO_DEV=1

WORKDIR /app

# Install dependencies first, separately from the app code. Docker caches each
# layer by its inputs — as long as pyproject.toml/uv.lock don't change, this
# layer is reused on every rebuild instead of re-resolving and re-downloading
# every dependency each time we edit a .py file.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project

# Now copy the actual application code and install it.
COPY . /app
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked

# Render assigns the listen port dynamically via $PORT at container start, so we
# need a shell to expand that variable — but plain shell-form CMD leaves /bin/sh
# as PID 1, which doesn't forward SIGTERM to its child on shutdown. `exec` makes
# the shell replace itself with our process instead of spawning a child, so it
# becomes PID 1 directly and receives signals correctly.
CMD ["sh", "-c", "exec uv run fastapi run app/main.py --host 0.0.0.0 --port $PORT"]
