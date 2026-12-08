# One image for api, worker and beat; docker-compose.yml chooses the command for each.
FROM python:3.12-slim

# Python must not write .pyc files: the container's root filesystem is read-only (D-45).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install dependencies first so Docker can cache this layer between code changes.
COPY pyproject.toml ./
# The dependency list is read from pyproject.toml, so it can never drift from local installs.
RUN pip install --upgrade pip \
    && python -c "import tomllib; print('\n'.join(tomllib.load(open('pyproject.toml','rb'))['project']['dependencies']))" > /tmp/requirements.txt \
    && pip install -r /tmp/requirements.txt && rm /tmp/requirements.txt

COPY . .

# Run as an unprivileged user (uid 1000), never as root.
# The audio mount points are created here, owned by that user, so the volumes inherit the ownership.
RUN useradd --uid 1000 --create-home mindsense \
    && mkdir -p /data/audio_store /data/audio_keys /models/whisper \
    && chown -R mindsense:mindsense /data /models && chmod 700 /data/audio_store /data/audio_keys
USER mindsense

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
