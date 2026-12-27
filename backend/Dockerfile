# Packages the backend, so AWS can run it.
FROM python:3.15.3-slim
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv
WORKDIR /app

# Packages come before our code, so a code change does not install them again.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache

COPY app app

# Not root, so a break-in can do less damage.
USER nobody

# The load balancer reuses connections for 60 seconds. We must keep them open for
# longer, or it sometimes picks one we just closed and the visitor gets an error.
CMD [".venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--timeout-keep-alive", "65"]
