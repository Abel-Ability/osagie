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

If GitHub Pages fails transiently on `actions/deploy-pages@v4` with `No artifacts named "github-pages" were found` (while Cloudflare succeeds), re-run the failed workflow job on GitHub or push an empty commit to re-trigger it.

Manual Cloudflare deploy (requires `npx wrangler login` or `CLOUDFLARE_API_TOKEN`):

```bash
npm run build
npx wrangler deploy
```

## Student Tools & Tutorial Videos

Student Tools cards on `/software` are defined in `softwareTools` inside `src/lib/publications-data.js`:

- Add a Google Drive `videoUrl` to a tool entry (`Assignment Submission (UG)`, `FYP Submission`, etc.) to show a compact Play button bar at the bottom of that card.
- Leave `videoUrl: ""` to keep the Play button hidden until a video is available (currently set as a placeholder on `Course Participation (UG)`).
- Other standalone tutorial videos remain in `tutorialVideos` in the same file.

## Admin Access

`/admin` provides a username/password login, restricted Apps Script dashboard, user management (admin), and password change. The link registry is `src/lib/admin-config.js` (`ADMIN_APPS`, with `roles: ['admin', 'coordinator']`); add future admin-only deployments there.

### Setup

1. In the credentials Sheet (`1JGIBmQpX9rauJZipAf81g2AkwxhWP2wpQBzkUtwLQck`), create an Apps Script project and paste `admin-auth/Code.gs` into `Code.gs`.
2. Run `setupFirstAdmin()` once from the Apps Script editor. It creates the `Dashboard_Users` tab with a salted SHA-256 hash of the existing credentials and clears the legacy plaintext cells.
3. Deploy as a Web App (**Execute as: Me**, **Who has access: Anyone**) and copy the `/exec` URL.
4. Restrict the Sheet's sharing to yourself only.
5. Set `VITE_ADMIN_API_URL` to the `/exec` URL as a GitHub Actions secret for Pages and in the Cloudflare project's build environment variables if Cloudflare Git integration does not read GitHub Actions secrets; for local development, put it in `.env`.

