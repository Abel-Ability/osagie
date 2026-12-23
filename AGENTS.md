# AGENTS.md

## Project Context

This is a frontend application for Dr. Abel U. Osagie's portfolio. Treat it as user-owned application code, keep changes focused on the user's request, and preserve existing project conventions.

## Key Files

- `src/`: frontend application source.
- `src/lib/admin-config.js`: `VITE_ADMIN_API_URL` and admin-only Apps Script link registry (`ADMIN_APPS`, with `roles`).
- `src/lib/admin-auth.js`: client API calls to the admin Apps Script endpoint and session handling (`verifyAdmin` returns `{ success: false, message }` on failure rather than `null`).
- `src/context/AdminAuthContext.jsx`: session context (`isAuthenticated` requires `session?.token`; validates stored sessions against the backend).
- `admin-auth/Code.gs`: standalone Apps Script auth backend for Sheet `1JGIBmQpX9rauJZipAf81g2AkwxhWP2wpQBzkUtwLQck` (`Dashboard_Users` tab, salted SHA-256 hashes, CacheService sessions, roles `admin`/`coordinator`).
- `src/pages/Admin.jsx`: `/admin` login, dashboard, user management, and password change.
- `src/pages/Software.jsx`: `/software` Student Tools (University of Abuja) cards (with inline Play button bars when `tool.videoUrl` is set) and standalone Tutorial Videos grid.
- `src/lib/publications-data.js`: publications, gallery, `softwareTools` (including `FYP Submission` and optional `videoUrl` fields; `Course Participation (UG)` has a blank placeholder), and `tutorialVideos`.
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
- GitHub Pages (`actions/deploy-pages@v4`) can occasionally fail transiently with `No artifacts named "github-pages" were found` even when the build and upload succeed (while Cloudflare still deploys); re-run the failed job in GitHub Actions or push an empty commit to recover.
- `verifyAdmin` returns `{ success: false, message }` on failure or missing token — callers must check `session?.token` (and `session.success !== false`) rather than `!session`.
- Git auth uses Git Credential Manager OAuth with the default browser; make sure the browser is signed into the `Abel-Ability` GitHub account (a `cbs-workspace` session yields 403 on push).
- Admin auth requires deploying `admin-auth/Code.gs` as a Web App (Execute as: Me, Anyone) and setting `VITE_ADMIN_API_URL` in GitHub Actions secrets for Pages and in the Cloudflare build environment if Cloudflare Git integration does not read GitHub Actions secrets. Run `setupFirstAdmin()` once in the Apps Script editor to migrate the legacy plaintext credentials into `Dashboard_Users` and clear the old cells; then restrict the Sheet's sharing to the owner only.
