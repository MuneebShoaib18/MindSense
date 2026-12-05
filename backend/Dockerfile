# One image for api, worker and beat; docker-compose.yml chooses the command for each.
FROM python:3.12-slim

# Python must not write .pyc files: the container's root filesystem is read-only (D-45).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install dependencies first so Docker can cache this layer between code changes.
COPY pyproject.toml ./
RUN pip install --upgrade pip && pip install "fastapi>=0.115" "uvicorn[standard]>=0.30" "sqlalchemy>=2.0" \
    "alembic>=1.13" "psycopg[binary]>=3.2" "pydantic-settings>=2.4" "celery[redis]>=5.4" "argon2-cffi>=23.1"

COPY . .

# Run as an unprivileged user (uid 1000), never as root.
# The audio mount points are created here, owned by that user, so the volumes inherit the ownership.
RUN useradd --uid 1000 --create-home mindsense \
    && mkdir -p /data/audio_store /data/audio_keys \
    && chown -R mindsense:mindsense /data && chmod 700 /data/audio_store /data/audio_keys
USER mindsense

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
