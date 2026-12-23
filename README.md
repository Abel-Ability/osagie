# Dr. Abel U. Osagie — Portfolio

## Tech Stack

- **Framework:** React 18 + Vite
- **Styling:** Tailwind CSS
- **Animation:** Framer Motion
- **Routing:** React Router v6
- **Package Manager:** npm (CI uses pnpm)

## Prerequisites

- Node.js >= 22
- npm (or pnpm for CI)

## Run Locally

```bash
npm install
npm run dev
```

## Checks

```bash
npm run lint
npm run typecheck
npm run build
```

`npm run typecheck` currently reports pre-existing JSX prop errors across several pages.

## Build for Production

```bash
npm run build
```

Set `VITE_BASE_PATH` for subpath hosting (e.g. `/osagie/` for GitHub Pages). The build outputs to `dist/` and copies `index.html` to `404.html` for SPA fallback.

## Deployment

Pushing to `main` on `https://github.com/Abel-Ability/osagie` automatically deploys via:

- **Cloudflare Workers Assets** (`abel.osagie.workers.dev`), configured in `wrangler.jsonc` (project `abel`, serves `./dist`).
- **GitHub Pages** via `.github/workflows/deploy-github-pages.yml` (builds with `VITE_BASE_PATH=/osagie/`).

Manual Cloudflare deploy (requires `npx wrangler login` or `CLOUDFLARE_API_TOKEN`):

```bash
npm run build
npx wrangler deploy
```

## Admin Access

`/admin` provides a username/password login and dashboard for administrative Google Apps Script links. The link registry is `src/lib/admin-config.js` (`ADMIN_APPS`); add future admin-only deployments there. The login gate is client-side only — protect sensitive Apps Scripts inside the Apps Script itself as well.

