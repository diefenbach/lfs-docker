# lfs-docker

Try [LFS](https://github.com/diefenbach/django-lfs) in one command: a ready shop with demo categories, products,
and pages.

```sh
docker run --rm -p 8000:8000 ghcr.io/diefenbach/lfs-docker
```

Then open http://localhost:8000/ for the shop and http://localhost:8000/manage/dashboard/ to manage it
(user `admin`, password `admin`). Stop it with Ctrl+C. Every container starts with the same fresh demo shop;
what you change is gone when it stops.

Another language for the shop: `-e DJANGO_LANGUAGE_CODE=de`.

**For trying LFS out only.** The image runs with debug on, SQLite, a known admin password, and Django's development
server. For a real shop start from [lfs-starter](https://github.com/diefenbach/lfs-starter).

## What is inside

The [lfs-starter](https://github.com/diefenbach/lfs-starter) template at the commit named in the `Dockerfile`
(`STARTER_REF`), its packages installed from PyPI, and a database filled by `seed.py` while the image is built.

## Development

| Command | What it does |
|---|---|
| `bin/setup` | build the image locally as `lfs-docker:latest` |
| `bin/run` | start it at http://127.0.0.1:8040/ (another port: `PORT=8050 bin/run`) |
| `bin/test` | build the image, start a container, and check the home page, a product page with its image, the stylesheets, and the admin login |

A release: push a tag `v<version>`. GitHub Actions tests the image and publishes it for amd64 and arm64 to
`ghcr.io/diefenbach/lfs-docker` as `:<version>` and `:latest`.
