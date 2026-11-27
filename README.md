# lyudeyun.github.io

Personal academic website: https://lyudeyun.github.io/

## Updating the site

1. Edit **`content.yaml`**. All content lives there: profile, news, publications, talks, service, and awards. The comments at the top of the file explain the format.
2. Preview locally (optional): `python3 build.py`, then open `index.html` in a browser.
3. Commit and push. The GitHub Action in `.github/workflows/deploy.yml` rebuilds `index.html` and deploys the site automatically.

`python3 build.py --check` only validates `content.yaml`.

## Files

| File | Purpose |
|---|---|
| `content.yaml` | All site content (the only file you normally edit) |
| `build.py` | Generates `index.html` from `content.yaml` + `template.html` (needs `pip3 install pyyaml`) |
| `template.html` | Page skeleton (head, nav, footer) |
| `style.css`, `main.js` | Design and interactions (dark mode, filters, news toggle) |
| `index.html` | Generated output. Do not edit by hand |
| `pubs/`, `photos/`, `CV.pdf` | Assets |
