# wahlwerk-site

The website of [wahlwerk](https://github.com/wahlwerk/wahlwerk): the engine's components
explained step by step, with real elections the engine reproduces exactly.

## The new site

It is built in `web/`, stage by stage, as [`PLAN.md`](PLAN.md) says and by the rules of
[`DESIGN.md`](DESIGN.md). It is not online yet. With `wahlwerk` and `wahlwerk-data` cloned
beside this repository:

```sh
uv run --project ../wahlwerk python web/build.py   # run the engine, write web/src/data/
cd web
npm install
npm run dev                                        # local server
npm run check                                      # types, must report no error and no warning
npm run build                                      # every page as finished HTML in web/build/
```

The page to try laws stands at `/try/`. The checks of the Python
part run in `web/`:

```sh
uv run --project ../../wahlwerk pytest test_data.py   # the seats shown are the published ones
uv run --project ../../wahlwerk ruff check .
MYPYPATH=python uv run --project ../../wahlwerk mypy --config-file ../../wahlwerk/pyproject.toml build.py official.py archive.py outlines.py python/workbench.py test_data.py
```

`BASE_FOLDER=wahlwerk-site npm run build` builds it for a folder of a host. The typeface is
Source Sans 3, whose licence (OFL) stands beside the font files in `web/src/lib/fonts/`.
The engine runs in the browser with [Pyodide](https://pyodide.org) (MPL-2.0), which `npm install`
fetches and `npm run dev` and `npm run build` copy into `web/static/python/`.

## The first site

It is online and its engine is no longer developed, so it cannot be built any more. With `wahlwerk` and `wahlwerk-data` cloned beside this repository:

```sh
uv sync                        # Python environment, the engine installed from ../wahlwerk
uv run python build.py         # derive the elections, write docs/data/elections.json

cd frontend
npm install
npm run dev                    # local server, serves docs/ as the public directory
npm run build                  # writes docs/index.html and docs/assets/
```

`docs/` is committed and served by GitHub Pages (branch `main`, folder `/docs`). The new site in
`web/` goes online through `.github/workflows/pages.yml`, once the source of GitHub Pages in the
settings of the repository is GitHub Actions; the old site then stands under `old/`.

## Licence

The site's code is GPL-3.0. The election data shown on it comes from wahlwerk-data and is
under its source's licence, which the page names with each result.
