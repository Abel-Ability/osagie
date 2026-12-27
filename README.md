# Abel Osagie Portfolio

Frontend application for Dr. Abel U. Osagie's academic portfolio website. Built with React, Vite, and Tailwind CSS. Deploys to GitHub Pages and Cloudflare Workers.

## Tech Stack

- **React 18** — UI framework
- **Vite 6** — build tool and dev server
- **Tailwind CSS** — styling
- **Framer Motion** — animations
- **React Router** — client-side routing
- **Google Apps Script** — backend for admin auth and CMS data

## Project Structure

```
src/
  pages/          # Route pages (About, Home, Publications, etc.)
  components/     # Reusable components
  lib/            # Utilities, data, CMS client
  styles/         # CSS files
  context/        # React contexts
  hooks/          # Custom hooks
admin-auth/
  Code.gs         # Apps Script backend (deploy as Web App)
public/
  _headers        # Security/CSP headers
```

## Getting Started

### Prerequisites

- Node.js 18+ and npm
- Git

### Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/Abel-Ability/osagie.git
   cd osagie
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. If the esbuild postinstall fails (common on Windows), run:
   ```bash
   node node_modules/esbuild/install.js
   ```

4. Create a `.env` file in the project root (needed for admin features):
   ```
   VITE_ADMIN_API_URL=<your Apps Script Web App URL>
   ```

   Skip this step if you only work on public pages.

### Running locally

```bash
npm run dev
```

Open `http://localhost:5173/` (or `5174` if 5173 is in use).

The dev server hot-reloads on file changes.

## Available Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Start dev server |
| `npm run build` | Production build (outputs to `dist/`) |
| `npm run lint` | Run ESLint |
| `npm run typecheck` | Run TypeScript type checking |
| `npm run preview` | Preview production build locally |

## Testing & Quality Checks

Run all three checks before finishing any code change:

```bash
npm run lint        # Must pass with no errors
npm run typecheck   # Only pre-existing JSX prop errors in Publications.jsx and Services.jsx are acceptable
npm run build       # Must succeed
```

### Notes

- `npm run typecheck` reports pre-existing JSX prop errors across several pages. Note them rather than attributing them to a new change.
- Never weaken tests or hide errors to make checks pass. Fix the root cause.
- If `npm run build` fails with `spawn EFTYPE`, run `node node_modules/esbuild/install.js`.

## Local review before commit / push

1. Make your code changes in `src/`.
2. Run `npm run dev` and review at `http://localhost:5173/` (or 5174).
3. Run all three quality checks (lint, typecheck, build); all must pass.
4. **Wait for explicit approval** before committing.
5. Only after approval: stage only changed files (`git add <changed files>`), commit (`git commit -m "descriptive message"`), push (`git push origin main`).

### Rules

- Do NOT commit or push without explicit user approval. Each change set stays uncommitted until confirmed.
- Stage only changed files; never `git add .`.
- Preserve existing project conventions.
- Edit existing files before creating new ones.

## Deployment

Pushing to `main` triggers two deployments automatically:

1. **GitHub Pages** — via `.github/workflows/deploy-github-pages.yml`
2. **Cloudflare Workers** — connected deployment (`abel.osagie.workers.dev`)

No manual Wrangler deploy is needed.

### Notes

- GitHub Pages can occasionally fail transiently with "No artifacts named github-pages were found". Re-run the failed job or push an empty commit to recover.
- Cloudflare deploys even when GitHub Pages fails.

## Files NOT to Commit

- `cms_*.csv` — sheet import files (kept locally only)
- `Personal website features.txt`, `Prompt-GAS ServiceTrainingForm.txt` — reference notes
- `.env` — contains `VITE_ADMIN_API_URL` secret
- `dist/`, `node_modules/`, `.wrangler/` — build artifacts

## Admin & CMS

The admin panel is at `/admin`. It requires:
- `VITE_ADMIN_API_URL` set in `.env` (local) or GitHub Actions secrets (production)
- Apps Script backend deployed as a Web App (local file `admin-auth/Code.gs`, not in Git)

CMS tabs (Announcements, Course_Participation, Software, Courses, Tutorial_Videos, Publications, Gallery, Training, Admin_Apps) are edited via the admin panel. Public pages fetch live data with localStorage caching (10 min TTL) and fall back to local data if unavailable.

## License

Private project. All rights reserved.