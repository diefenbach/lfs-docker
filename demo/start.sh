#!/bin/sh
# Start the public demo with gunicorn (see demo/settings.py for the environment). Without DJANGO_SECRET_KEY each
# container gets a new random key; a reset recreates the container, which ends all sessions anyway.
set -eu
export DJANGO_SETTINGS_MODULE=demo.settings
if [ -z "${DJANGO_SECRET_KEY:-}" ]; then
    DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"
    export DJANGO_SECRET_KEY
fi
# One worker with threads by default: a demo has few visitors at once, and each worker costs about 80 MB.
exec gunicorn project.wsgi:application --bind 0.0.0.0:8000 --workers "${GUNICORN_WORKERS:-1}" --threads 4 --timeout 30 \
    --max-requests 1000 --max-requests-jitter 100 --access-logfile - --error-logfile -
