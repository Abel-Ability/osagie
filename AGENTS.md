# AGENTS.md

## Project Context

This is a frontend application for Dr. Abel U. Osagie's portfolio. Treat it as user-owned application code, keep changes focused on the user's request, and preserve existing project conventions.

## Key Files

- `src/`: frontend application source.
- `src/lib/admin-config.js`: `VITE_ADMIN_API_URL`, `ADMIN_SESSION_KEY`, `ADMIN_SESSION_DURATION`, and `ADMIN_APPS` (admin-only Apps Script link registry with `roles`).
- `src/lib/admin-auth.js`: client API calls to the admin Apps Script endpoint and session handling (`adminRequest`, `verifyAdmin`, `createAdminSession`, `getAdminSession`, `verifyAdmin`, `validateSession`, `logoutAdmin`, `listAdminUsers`, `addAdminUser`, `setAdminUserActive`, `resetAdminUserPassword`, `revokeAdminUserSessions`, `changeAdminPassword`, `cmsList`, `cmsAdd`, `cmsUpdate`, `cmsDelete`, `cmsReorder`).
- `src/lib/cms-client.js`: public CMS fetch with localStorage caching (`fetchCmsTab`, `fetchCmsSoftwareTools`, `fetchCmsTutorialVideos`, `fetchCmsGallery`, `fetchCmsTraining`, `fetchCmsPublications`, `fetchAllCms`, `getCachedCms`, `setCachedCms`, `cmsCacheKey`, `isActive`) plus per-tab normalizers (`normalizeSoftwareTool`, `normalizeTutorialVideo`, `normalizeGalleryImage`, `normalizeTrainingProgramme`, `normalizePublication`).
- `src/components/admin/CmsEditor.jsx`: admin CMS editor component — generic add/edit/delete/toggle/reorder UI for all 7 CMS tabs, driven by `FIELD_CONFIG` per tab.
- `src/context/AdminAuthContext.jsx`: session context (`isAuthenticated` requires `session?.token`; validates stored sessions against the backend).
- `admin-auth/Code.gs`: standalone Apps Script auth backend for Sheet `1JGIBmQpX9rauJZipAf81g2AkwxhWP2wpQBzkUtwLQck` (`Dashboard_Users` tab, salted SHA-256 hashes, CacheService sessions, roles `admin`/`coordinator`) PLUS protected CMS CRUD endpoints (`cmsList` public; `cmsAdd`/`cmsUpdate`/`cmsDelete`/`cmsReorder` admin-only via `dashAuth_(token, ['admin'])`) backed by sheet tabs `Announcements`, `Software_Tools`, `Tutorial_Videos`, `Publications`, `Gallery`, `Training`, `Admin_Apps`.
- `src/components/AnnouncementMarquee.jsx`: scrolling ticker that reads announcements from the CMS `Announcements` tab.
- `src/pages/Admin.jsx`: `/admin` login, dashboard, user management, password change, and CMS editor tabs (admin-only).
- `src/pages/Software.jsx`: `/software` Student Tools (University of Abuja) cards + Tutorial Videos grid; fetches from CMS with local fallback.
- `src/pages/Training.jsx`: `/training` programmes grid; fetches from CMS with local fallback.
- `src/pages/Gallery.jsx`: `/gallery` map gallery; fetches from CMS with local fallback.
- `src/pages/Publications.jsx`: `/publications` peer-reviewed listings with filters, citations, pagination; fetches from CMS with local fallback.
- `src/lib/publications-data.js`: local fallback data for publications, gallery images, software tools, tutorial videos, training programmes, services, research areas, academic profiles.
- `vite.config.js`: Vite configuration (uses `VITE_BASE_PATH`, defaults to `/`).
- `public/_headers`: security/CSP headers for static hosting.
- `wrangler.jsonc`: Cloudflare Workers Assets config (project `abel`, serves `./dist`, SPA fallback).
- `.github/workflows/deploy-github-pages.yml`: GitHub Pages deploy on push to `main`.
- `package.json`: dependencies and scripts.

## CMS Sheet Tab Schema

Each CMS tab has its own column set. Headers are auto-created by `cmsSheet_()` / `cmsEnsureHeaders_()` if missing:

| Tab | Columns |
|-----|---------|
| `Announcements` | Id, Date, Title, Content, Category, Notes, Active |
| `Software_Tools` | Id, Title, Content, Image, Notes, URL, Active |
| `Tutorial_Videos` | Id, Title, URL, Active |
| `Publications` | Id, Year, Authors, Title, Journal, Category, Abstract, URL, DOI, Active |
| `Gallery` | Id, Title, Content, Category, Notes, URL, Active |
| `Training` | Id, Title, Content, Notes, Active |
| `Admin_Apps` | Id, Title, Content, Notes, URL, Active |

`Active` column values: `yes`/`no`. Items with `Active=no` are filtered out on public pages.

## Working Notes

- Use `npm run dev` for local development.
- Run the relevant checks from `package.json` before finishing code changes: `npm run lint`, `npm run typecheck`, `npm run build`.
- `npm run typecheck` currently reports pre-existing JSX prop errors across several pages; note them rather than attributing them to a new change.
- `esbuild` requires its postinstall to succeed; if `npm run build` fails with `spawn EFTYPE`, reinstall `esbuild` or run `node node_modules/esbuild/install.js`.
- Pushing to `main` on `https://github.com/Abel-Ability/osagie` triggers both the GitHub Pages workflow and the connected Cloudflare deployment (`abel.osagie.workers.dev`); no manual Wrangler deploy is needed.
- GitHub Pages (`actions/deploy-pages@v4`) can occasionally fail transiently with `No artifacts named "github-pages" were found` even when the build and upload succeed (while Cloudflare still deploys); re-run the failed job in GitHub Actions or push an empty commit to recover.
- `verifyAdmin` returns `{ success: false, message }` on failure or missing token — callers must check `session?.token` (and `session.success !== false`) rather than `!session`.
- Git auth uses Git Credential Manager OAuth with the default browser; make sure the browser is signed into the `Abel-Ability` GitHub account (a `cbs-workspace` session yields 403 on push).
- Admin auth requires deploying `admin-auth/Code.gs` as a Web App (Execute as: Me, Anyone) and setting `VITE_ADMIN_API_URL` in GitHub Actions secrets for Pages and in the Cloudflare build environment if Cloudflare Git integration does not read GitHub Actions secrets. For local dev, put it in `.env`.
- Google Scholar metrics on `/publications` come from the public `scholarMetrics` action in `admin-auth/Code.gs`, backed by `PropertiesService` (`SCHOLAR_METRICS`). Run `setupScholarTrigger()` once in the Apps Script editor to create the daily `scholarRefresh` trigger and populate the initial snapshot; redeploy the Web App afterwards. If Scholar blocks scraping, the site falls back to `SCHOLAR_FALLBACK` in `src/lib/scholar-client.js`.
- Run `setupFirstAdmin()` once in the Apps Script editor to migrate legacy plaintext credentials into `Dashboard_Users` and clear the old cells; then restrict the Sheet's sharing to the owner only.
- After deploying `Code.gs`, open each CMS tab in `/admin` once so `cmsEnsureHeaders_()` creates/validates the sheet headers. Then import the matching `cms_*.csv` file (kept locally, not committed) into each tab via File → Import → Upload → Replace data.
- The CMS tabs in `/admin` are admin-only. Coordinators see only the Admin Apps tab.
- Public pages fetch live JSON from Apps Script with localStorage caching (10 min TTL) and a 3-second slow-fetch timeout, falling back to `src/lib/publications-data.js` if the network is slow or unavailable.
- Git Credential Manager OAuth with the default browser; make sure the browser is signed into the `Abel-Ability` GitHub account.
- Files intentionally kept locally but NOT committed: `Personal website features.txt`, `Prompt-GAS ServiceTrainingForm.txt`, `cms_*.csv` (added to `.gitignore`).

## Commit & Push Workflow

1. Make your code changes.
2. Run `npm run lint`, `npm run typecheck`, `npm run build` — all must pass.
3. `git add <changed files>`
4. `git commit -m "descriptive message"`
5. `git push origin main` — triggers GitHub Pages + Cloudflare deployment automatically.

## Do Not Commit

- `cms_*.csv` — sheet import files kept locally only.
- `Personal website features.txt`, `Prompt-GAS ServiceTrainingForm.txt` — reference notes.
- `.env` — contains `VITE_ADMIN_API_URL` secret.
- `dist/`, `node_modules/`, `.wrangler/` — build artifacts.
