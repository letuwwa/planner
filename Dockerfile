FROM debian:trixie-slim AS css
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl
WORKDIR /build
COPY scripts/tailwind.sh scripts/
RUN mkdir -p src/planner/styles src/planner/static \
    && echo '@import "tailwindcss";' > src/planner/styles/app.css \
    && scripts/tailwind.sh
COPY src src
RUN scripts/tailwind.sh

FROM python:3.14-slim AS app
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never
WORKDIR /build
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src src
COPY --from=css /build/src/planner/static/app.css src/planner/static/app.css
RUN uv sync --frozen --no-dev --no-editable

FROM python:3.14-slim
RUN useradd --create-home --uid 1000 planner && install -d -o planner -g planner -m 700 /data
COPY --from=app /build/.venv /build/.venv
ENV PATH=/build/.venv/bin:$PATH PLANNER_DATA_DIR=/data PYTHONUNBUFFERED=1
USER planner
VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=30s --start-period=5s --start-interval=1s \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"]
# Exactly one worker: the unlocked key lives in that process's memory.
CMD ["gunicorn", "--workers=1", "--threads=8", "--bind=0.0.0.0:8000", "--worker-tmp-dir=/dev/shm", "planner:create_app()"]
