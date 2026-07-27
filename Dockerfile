        # syntax=docker/dockerfile:1
        FROM python:3.12-slim AS base
        ENV PYTHONUNBUFFERED=1 \
            PYTHONDONTWRITEBYTECODE=1 \
            PIP_NO_CACHE_DIR=1
        WORKDIR /app
        RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*

        FROM base AS builder
        COPY pyproject.toml ./
        COPY src ./src
        RUN pip install --upgrade pip && pip install --prefix=/install .

        FROM base AS runtime
        COPY --from=builder /install /usr/local
        COPY src ./src
        RUN useradd --create-home --uid 1000 appuser && chown -R appuser /app
        USER appuser
        EXPOSE 8000
CMD ["uvicorn", "imgproc.main:app", "--host", "0.0.0.0", "--port", "8000"]
