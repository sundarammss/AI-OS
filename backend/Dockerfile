FROM python:3.14-slim-trixie

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    UV_PYTHON_DOWNLOADS=never
WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project
COPY . .

RUN useradd --create-home --uid 10001 aios \
    && mkdir -p uploads chroma_data \
    && chown aios:aios uploads chroma_data
USER aios

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
