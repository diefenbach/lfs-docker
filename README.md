# lfs-docker

Try [LFS](https://github.com/diefenbach/django-lfs) in one command: a ready clothing shop with about 25 products
from invented brands, variants by size and colour, filters, a configurable product, a voucher (`WELCOME10`), reviews,
and 40 sample orders for the dashboard.

```sh
docker run --rm --pull=always -p 8000:8000 ghcr.io/diefenbach/lfs
```

Then open http://localhost:8000/ for the shop and http://localhost:8000/manage/dashboard/ to manage it
(user `admin`, password `admin`). Stop it with Ctrl+C. Every container starts with the same fresh demo shop;
what you change is gone when it stops.

Another language for the shop: `-e DJANGO_LANGUAGE_CODE=de`.

**For trying LFS out only.** The image runs with debug on, SQLite, a known admin password, and Django's development
server. For a real shop see the installation guide in the [LFS documentation](https://docs.django-lfs.com/).

## Public demo

The same image runs the public demo (demo.django-lfs.com) with `demo/start.sh`: gunicorn with debug off, static
files from WhiteNoise, and its own database `demo.sqlite3` in which `admin` cannot log in and the demo manager
`demo@example.com` / `demo` may use the management only. `demo/` holds its settings and a middleware that shows a
banner with the login on every page, marks pages `noindex`, refuses requests over 2 MB, Django's admin, and changing
a password or e-mail. Mails go to the demo's [Mailpit](https://mailpit.axllent.org/) (`EMAIL_HOST`, `EMAIL_PORT`),
whose inbox is public at `/mails/`, as the banner says; without `EMAIL_HOST` they are dropped. Uploaded files other than images are
served sandboxed and as downloads. The demo also shows the [lfs-carousel](https://github.com/diefenbach/lfs-carousel)
add-on: three slides on the home page, which the demo manager can edit under Shop > Carousel; the plain image leaves
it out. A reset is recreating the container.

```sh
docker run -d -p 127.0.0.1:8000:8000 -e DJANGO_ALLOWED_HOSTS=demo.django-lfs.com \
    -e DJANGO_CSRF_TRUSTED_ORIGINS=https://demo.django-lfs.com -e DJANGO_BEHIND_PROXY=true \
    ghcr.io/diefenbach/lfs:<version> demo/start.sh
```

Run a released tag, not `:latest`, so a reset (recreating the container) never changes the version. It expects a
reverse proxy with HTTPS in front (session cookies are secure-only). Optional: `DJANGO_SECRET_KEY` (otherwise a new
random key per container), `DEMO_RESET_INTERVAL` (banner text, default "every hour"), `GUNICORN_WORKERS` (default 1,
with 4 threads each).

## What is inside

| Path | What it is |
|---|---|
| `manage.py`, `project/` | the shop: a Django project with LFS, its default theme, and `lfs-canonical` (settings, URLs, WSGI) |
| `pyproject.toml`, `uv.lock` | the packages, with `django-lfs` pinned to the release the image is tagged with; the image installs exactly the versions in `uv.lock` |
| `demo/` | the public demo: settings and URLs on top of `project/`, its middleware, `prepare.py` (its database and carousel), and `start.sh` |
| `Dockerfile` | installs the packages, builds both databases (demo data from LFS's `lfs_seed`, the superuser admin / admin) and the static files |

## Development

| Command | What it does |
|---|---|
| `bin/setup` | build the image locally as `lfs-docker:latest` |
| `bin/run` | start it at http://127.0.0.1:8045/ (another port: `PORT=8055 bin/run`) |
| `bin/test` | build the image, start a container, and check the home page, a product page with its image, the stylesheets, and the admin login; then the same for the public demo, its carousel, and its guards |

A release: push a tag `v<version>`. GitHub Actions tests the image and publishes it for amd64 and arm64 to
`ghcr.io/diefenbach/lfs` as `:<version>` and `:latest`. The tag is the LFS version: `v1.19.2` publishes
`ghcr.io/diefenbach/lfs:1.19.2`. Only when the same LFS needs a second image (a fix in this repository, newer
packages), tag a post-release: `v1.19.2.post1`, then `v1.19.2.post2` (image `:1.19.2.post1`). Tags follow PEP 440
like LFS itself, so a rebuild sorts after the first image; a `-1` suffix would be a SemVer pre-release and sort
before it.

### A new LFS release

1. Set the new version in `pyproject.toml` (`"django-lfs==1.18.0"`).
2. `uv lock --upgrade` takes it and the newest allowed versions of the other packages (`uv lock` alone changes
   only django-lfs and what it needs).
3. `bin/test`; then commit `pyproject.toml` and `uv.lock`, merge, and tag the release `v1.18.0`:
   `git tag -a v1.18.0 -m "lfs-docker 1.18.0" && git push origin v1.18.0`.
