# AGENTS.md

## Project Context

This is a frontend application for Dr. Abel U. Osagie's portfolio. Treat it as user-owned application code, keep changes focused on the user's request, and preserve existing project conventions.

## Key Files

- `src/`: frontend application source.
- `src/lib/admin-config.js`: admin credentials hash and admin-only Apps Script link registry (`ADMIN_APPS`).
- `src/pages/Admin.jsx`: `/admin` login and dashboard.
- `vite.config.js`: Vite configuration (uses `VITE_BASE_PATH`, defaults to `/`).
- `public/_headers`: security/CSP headers for static hosting.
- `wrangler.jsonc`: Cloudflare Workers Assets config (project `abel`, serves `./dist`, SPA fallback).
- `.github/workflows/deploy-github-pages.yml`: GitHub Pages deploy on push to `main`.
- `package.json`: dependencies and scripts.

## Working Notes

- Use `npm run dev` for local development.
- Run the relevant checks from `package.json` before finishing code changes: `npm run lint`, `npm run typecheck`, `npm run build`.
- `npm run typecheck` currently reports pre-existing JSX prop errors across several pages; note them rather than attributing them to a new change.
- `esbuild` requires its postinstall to succeed; if `npm run build` fails with `spawn EFTYPE`, reinstall `esbuild` or run `node node_modules/esbuild/install.js`.
- Pushing to `main` on `https://github.com/Abel-Ability/osagie` triggers both the GitHub Pages workflow and the connected Cloudflare deployment (`abel.osagie.workers.dev`); no manual Wrangler deploy is needed.
- Git auth uses Git Credential Manager OAuth with the default browser; make sure the browser is signed into the `Abel-Ability` GitHub account (a `cbs-workspace` session yields 403 on push).
