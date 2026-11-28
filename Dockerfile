# syntax=docker/dockerfile:1.10
# A ready-to-try LFS shop: the lfs-starter template with its packages from PyPI, a database with demo data built
# into the image, and Django's development server. Each container starts with the same fresh demo shop.
# For trying LFS out only, not for running a real shop (debug on, SQLite, development server).
FROM python:3.12.16-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv

# The lfs-starter commit the image is built from; update it to take changes of the template.
ARG STARTER_REF=686212cbd07477ade375511d7ea8bcb7e848b404
ADD https://github.com/diefenbach/lfs-starter.git#${STARTER_REF} /app
WORKDIR /app

ENV DJANGO_DEBUG=true \
    PATH=/app/.venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_NO_CACHE=1

RUN uv sync --no-dev -q

COPY seed.py /app/seed.py
RUN python manage.py migrate -v0 \
    && python manage.py lfs_init \
    && python -W ignore seed.py \
    && useradd --no-create-home shop \
    && chown -R shop /app
USER shop

EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000", "--noreload"]
