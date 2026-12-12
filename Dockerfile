# syntax=docker/dockerfile:1.10
# A ready-to-try LFS shop: the shop project here with the packages pinned in uv.lock, a database with demo data built
# into the image, and Django's development server. Each container starts with the same fresh demo shop.
# For trying LFS out only, not for running a real shop (debug on, SQLite, development server).
# The same image runs the public demo with `demo/start.sh` (gunicorn, debug off, its own database; see demo/).
FROM python:3.12.16-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv

WORKDIR /app

ENV DJANGO_DEBUG=true \
    PATH=/app/.venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_NO_CACHE=1

# Exactly the versions in uv.lock (the build fails if it does not match pyproject.toml).
COPY pyproject.toml uv.lock /app/
RUN uv sync --locked --no-dev --extra production -q

COPY manage.py /app/
COPY project /app/project
COPY demo /app/demo
RUN python manage.py migrate -v0 \
    && python manage.py lfs_init \
    && python -W ignore manage.py lfs_seed \
    && DJANGO_SUPERUSER_PASSWORD=admin python manage.py createsuperuser --noinput --username admin --email admin@example.com \
    && DJANGO_SECRET_KEY=build-only python -W ignore -m demo.prepare \
    && DJANGO_SETTINGS_MODULE=demo.settings DJANGO_SECRET_KEY=build-only python manage.py collectstatic --noinput -v0 \
    && useradd --no-create-home shop \
    && chown -R shop /app
USER shop

EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000", "--noreload"]
