# Deployment

**Status: prepared, not published.** Nothing has been deployed and no account has been created.
Publishing waits for the vector tiles (tippecanoe in Docker, Phase 4), for the reuse permissions
of some sources (`docs/permission-requests/`) and for the public title of the site.

The site is static: `web/` builds to plain files in `web/dist/` (the map and the
"Sources & methodology" page). The only large files are the PMTiles tile sets, which MapLibre
reads with HTTP range requests straight from a file host; no tile server is needed. So any
host works as long as:

- the web files are served as static files (no rewrites needed: both pages are real `.html`);
- the `.pmtiles` files are served with **range requests** (`Range` → `206 Partial Content`),
  **CORS** for the site's origin, and a stable **ETag**.

The chosen target is **Cloudflare Pages** (web) + **Cloudflare R2** (tiles). The build itself
does not depend on it.

## 1. Build the tiles

```powershell
.venv\Scripts\python.exe pipeline\build_tiles.py GEOMETRY.geojson DATA.csv tiles\<file>.pmtiles
```

One file per geographic level, named after the level's `file` stem in `web/src/levels.ts`
(`us_county.pmtiles`, `us_state.pmtiles`, `europe_NUTS3.pmtiles`, …), all in one folder.
They are not versioned in git (`tiles/*.pmtiles`).

> The web app still reads the development GeoJSON; switching it to the PMTiles sources is the
> pending tiles task of Phase 4. Until that lands, a deployment build shows an empty map.

## 2. Build the site

The deployment build needs the public URL of the folder holding the `.pmtiles` files:

```powershell
Copy-Item web\.env.deploy.example web\.env.deploy
```

Edit `web\.env.deploy` (git-ignored): `VITE_TILES_URL` (required, absolute `https://` URL, no
query string; `http://localhost` is accepted for local tests) and `VITE_BASE` (optional, `/`
unless the site lives under a sub-path). The same variables can be set in the hosting
platform's build settings instead of the file. Then:

```powershell
npm --prefix web ci
```

```powershell
npm --prefix web run build:deploy
```

`build:deploy` (= `tsc && vite build --mode deploy`) stops with an error if `VITE_TILES_URL`
is missing or not https, and leaves the development GeoJSON (`web/public/dev/`, tens of MB) out
of `web/dist/`. The plain `npm run build` stays unchanged for development. Both values are
compiled into the public JavaScript: never put secrets in them.

Check the result locally with `npm --prefix web run preview` (port 4173).

## 3. Cloudflare R2 (tiles)

Steps for the account owner (creating the account and accepting the terms is done by hand):

1. Create a bucket, e.g. `globo-censos-tiles` (dashboard, or `npx wrangler r2 bucket create globo-censos-tiles`).
2. Upload the tile sets under a version prefix, so a new release never mixes with cached old files:

   ```powershell
   npx wrangler r2 object put globo-censos-tiles/v1/us_county.pmtiles --file tiles\us_county.pmtiles --remote
   ```

   For very large files check wrangler's current upload size limit; above it use any
   S3-compatible client (rclone, AWS CLI) against the bucket's S3 endpoint.
3. Make the bucket public through a **custom domain** (e.g. `tiles.<your domain>`). The
   `r2.dev` address is meant for development and rate-limited; do not use it for the public site.
4. Add a **CORS policy** (bucket settings → CORS policy) allowing `GET`/`HEAD` with the `range`
   header from the site's origins and exposing `etag`; template in
   `docs/deploy/r2-cors.example.json` (replace the origins).
5. Set `VITE_TILES_URL=https://tiles.<your domain>/v1` and rebuild the site.

Check from a terminal that ranges and CORS work (expect `206` and an
`access-control-allow-origin` header):

```powershell
curl.exe -s -o NUL -D - -H "Range: bytes=0-16383" -H "Origin: https://<site origin>" https://tiles.<your domain>/v1/us_county.pmtiles
```

## 4. Cloudflare Pages (web)

Either upload the built folder directly:

```powershell
npx wrangler pages deploy web\dist --project-name globo-censos
```

or connect the repository (once it exists, Q28) with these build settings:

| setting | value |
|---|---|
| build command | `npm --prefix web ci && npm --prefix web run build:deploy` |
| output directory | `web/dist` |
| environment variables | `VITE_TILES_URL` (and `VITE_BASE` if needed); Node version matching `web/package.json` |

Pages has a per-file size limit: this is another reason why the tiles go to R2 and why the
deployment build drops `public/dev/`. Check the current Pages and R2 limits and free-plan quotas
before publishing; they have not been verified here.

## 5. Updating

- New data: rebuild the affected `.pmtiles`, upload them under a **new prefix** (`v2/`), change
  `VITE_TILES_URL`, rebuild and redeploy the site; delete the old prefix later.
- Text or UI changes only: rebuild and redeploy the site; the tiles stay.

## Prototype on GitHub Pages (published 2026-12-03)

A public prototype is live at <https://cri-lab.github.io/orbis-gentium/>. It is a **plain build** served
under a sub-path that keeps the development data (`dev/`: PMTiles per level, region properties, per-mode
breakdowns), so it needs no separate tile host: GitHub Pages answers range requests on the `.pmtiles` files.

```powershell
$env:VITE_BASE = "/orbis-gentium/"; npm --prefix web run build
```

```powershell
.venv\Scripts\python.exe pipeline\prune_site_for_prototype.py web\dist
```

From Git Bash, prefix the build with `MSYS_NO_PATHCONV=1`, or the shell rewrites the base path.

`prune_site_for_prototype.py` (settings in `config/prototype_site.yaml`) removes the per-level GeoJSON the app
never requests and blanks every breakdown from the sources whose reuse permission is still pending
(`docs/permission-requests/`): those regions show "no data" in the prototype. The result (about 195 MB) is
committed, with an empty `.nojekyll` file, to the `main` branch of the separate repository
`cri-lab/orbis-gentium`, whose GitHub Pages source is that branch. To update the prototype, rebuild, prune,
and push a new commit there.

## Other hosts

The same `web/dist/` + tiles folder works elsewhere: GitHub Pages or Netlify for the site, and
any object store or web server with range requests and CORS (S3, GCS, nginx…) for the tiles.
Only steps 3–4 change.
