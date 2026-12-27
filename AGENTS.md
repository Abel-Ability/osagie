# AGENTS.md

Frontend portfolio for Dr. Abel U. Osagie. React 18 + Vite 6 + Tailwind CSS. Google Apps Script backend for admin auth + CMS data. Deploys to GitHub Pages and Cloudflare Workers on push to `main`.

## Commands

- `npm run dev` — dev server (localhost:5173, or 5174). Hot-reloads.
- `npm run build` — `vite build` then copies `dist/index.html` → `dist/404.html` (SPA fallback).
- `npm run lint` — ESLint (`eslint . --quiet`). Lints `src/components`, `src/pages`, `src/Layout.jsx` only; ignores `src/lib` and `src/components/ui`.
- `npm run typecheck` — `tsc -p ./jsconfig.json`. Checks `src/components`, `src/pages`, `src/Layout.jsx` only (excludes `src/lib`, `src/components/ui`, `src/api`). Pre-existing JSX prop errors exist; do not attribute new ones to your change.
- `npm run preview` — preview production build.

No test command exists; there are no test files.

## Setup

1. `npm install` (if esbuild postinstall fails: `node node_modules/esbuild/install.js`).
2. Create `.env` with `VITE_ADMIN_API_URL=<Apps Script Web App URL>` (needed for `/admin`; skip for public-page work). `VITE_WEB3FORMS_KEY` is also in `.env`.
3. `npm run dev` — open `http://localhost:5173/`.

## Checks before finishing

Run `lint -> typecheck -> build`. All must pass. If build fails with `spawn EFTYPE`, run `node node_modules/esbuild/install.js`.

## Architecture

- `src/App.jsx` — React Router routes (`/`, `/about`, `/publications`, `/publications/:slug`, `/gallery`, `/software`, `/services`, `/contact`, `/terms`, `/admin`). `basename` = `import.meta.env.BASE_URL` (defaults `/`; CI sets `/osagie/`).
- `src/lib/admin-auth.js` — client calls to the Apps Script backend (`adminRequest`, `verifyAdmin`, `createAdminSession`, `cmsList/Add/Update/Delete/Reorder`, etc.).
- `src/lib/cms-client.js` — public CMS fetch with localStorage caching (10 min TTL), 3s slow-fetch timeout, fallback to `src/lib/publications-data.js`.
- `src/context/AdminAuthContext.jsx` — `isAuthenticated` requires `session?.token`. `verifyAdmin` returns `{ success: false, message }` on failure; check `session?.token`, not `!session`.
- `admin-auth/Code.gs` — local-only Apps Script backend, not in Git (`.gitignore`). Apps Script backend (Sheet `1JGIBmQpX9rauJZipAf81g2AkwxhWP2wpQBzkUtwLQck`, `admin` tab). Deploy as Web App (Execute as: Me, Anyone). Run `setupFirstAdmin()` once to migrate legacy credentials; then restrict Sheet sharing to owner. Run `createAllTabs()` once to make every tab with its header row.
- CMS tabs: `Announcements`, `Course_Participation` (student tools), `Software` (the three app cards), `Courses`, `Tutorial_Videos`, `Publications`, `Gallery`, `Training`, `Admin_Apps`. `Active` = `yes`/`no`; `no` is filtered out on public pages.
- Page sections (show/hide/order) are `Site_Content` rows with `Page=sections`, `Section=<page key>`, `Label=<section id>`, `Value=yes|no`, `Order=<number>`. Defaults and ids live in `src/lib/page-sections.js`; pages wrap blocks in `<Sections page="…"><Section id="…">` from `src/components/layout/Sections.jsx`.
- Profile photo upload uses `src/lib/file-upload.js` (imgbb). No Apps Script change is needed for it.
- Admin tabs are admin-only; coordinators see only `Admin_Apps`.
- Google Scholar metrics edited in `/admin` → Site Content (`Site_Content` tab, `Page=publications`, `Section=scholar`, labels `citations`, `hIndex`, `byYear` as `Year:Count` pairs). Falls back to `SCHOLAR_FALLBACK` in `src/lib/scholar-client.js`.

## Deployment

Push to `main` triggers GitHub Pages (`.github/workflows/deploy-github-pages.yml`, uses pnpm, `VITE_BASE_PATH=/osagie/`) and Cloudflare Workers (`abel.osagie.workers.dev`, serves `./dist`, SPA fallback). No manual Wrangler deploy. GitHub Pages can transiently fail with "No artifacts named github-pages were found"; re-run the job or push an empty commit.

## Local review before commit / push

1. Run `npm run dev` and review changes at `http://localhost:5173/` (or 5174).
2. Run `lint -> typecheck -> build`; all must pass.
3. Show the changes and **wait for my explicit OK** before committing.
4. Only after approval: stage changed files (`git add <changed files>`, never `git add .`), commit (`git commit -m "descriptive message"`), push (`git push origin main`).

## Git / commit workflow

- Do NOT commit or push without explicit user approval. Each change set stays uncommitted until confirmed.
- Stage only changed files: `git add <changed files>` (never `git add .`).
- Commit: `git commit -m "descriptive message"` (1-2 sentences, why).
- Push: `git push origin main`.
- Git auth uses Git Credential Manager OAuth; browser must be signed into the `Abel-Ability` GitHub account (a `cbs-workspace` session yields 403 on push).

## Do NOT commit

- `.env` (secrets), `cms_*.csv` (local sheet imports), `Personal website features.txt`, `Prompt-GAS ServiceTrainingForm.txt`, `dist/`, `node_modules/`, `.wrangler/`.
