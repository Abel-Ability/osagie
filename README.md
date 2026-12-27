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
admin-auth/       # local only, not in Git
  Code.gs         # Apps Script backend (deploy as Web App by hand)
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

## Git login and pushing to `main`

- Remote: `https://github.com/Abel-Ability/osagie`. Branch: `main`.
- This repo uses Git Credential Manager (OAuth). The first push opens a browser window. Sign in as **Abel-Ability**.
- If the browser is signed in as `cbs-workspace`, the push fails with 403. Sign out, sign in as Abel-Ability, then push again.
- Check the author name on your commits:
  ```bash
  git config user.name    # Ability
  git config user.email   # abel.osagie@uniabuja.edu.ng
  ```
- Normal push:
  ```bash
  git status              # must be clean
  git push origin main
  ```
- Push rejected as not fast-forward: run `git pull --rebase origin main`, fix conflicts, run the three checks, push again. Do not force-push.
- After a history rewrite, the push needs `git push --force-with-lease origin main`. Never use plain `--force`.
- On another computer that still has the old history, clone the repo again. Do not pull.

## History rewrite (files kept out of Git)

`admin-auth/`, `Archive/` and `.devcontainer/` are not in the repo, and not in any old commit. They were removed with `git-filter-repo` on 2026-12-27. The `cpd-est_web/` app files came back later; `cpd_est.py` stays local.

- `.gitignore` blocks these paths. Do not commit them again.
- Back up before any rewrite:
  ```bash
  git bundle create .freebuff/pre-rewrite.bundle --all
  ```
- `git filter-repo` deletes the `origin` remote. Add it back, then push:
  ```bash
  git remote add origin https://github.com/Abel-Ability/osagie
  git fetch origin
  git push --force-with-lease origin main
  git branch --set-upstream-to=origin/main main
  ```
- A rewrite changes every commit hash. Tell the owner before you start.

## Deployment

Pushing to `main` triggers two deployments automatically:

1. **GitHub Pages** — via `.github/workflows/deploy-github-pages.yml`
2. **Cloudflare Workers** — connected deployment (`abel.osagie.workers.dev`)

No manual Wrangler deploy is needed.

The `cpd-est_web/` Streamlit app deploys on Streamlit Cloud from `cpd-est_web/cpd_est_web.py`. Streamlit Cloud installs the packages in `cpd-est_web/requirements.txt`. Keep that file in Git, or the app stops with `ModuleNotFoundError`. Reboot the app in Streamlit Cloud after a fix.

### Notes

- GitHub Pages can occasionally fail transiently with "No artifacts named github-pages were found". Re-run the failed job or push an empty commit to recover.
- Cloudflare deploys even when GitHub Pages fails.

## Files NOT to Commit

- `cms_*.csv` — sheet import files (kept locally only)
- `Personal website features.txt`, `Prompt-GAS ServiceTrainingForm.txt` — reference notes
- `.env` — contains `VITE_ADMIN_API_URL` secret
- `dist/`, `node_modules/`, `.wrangler/` — build artifacts
- `admin-auth/` — `Code.gs` deploy code, deployed by hand in Apps Script
- `cpd-est_web/cpd_est.py` — local file only. The other `cpd-est_web` app files and `requirements.txt` are committed.
- `Archive/`, `.devcontainer/` — removed from the repo
- `.freebuff/` — local backup bundle

## Admin & CMS

The admin panel is at `/admin`. It requires:
- `VITE_ADMIN_API_URL` set in `.env` (local) or GitHub Actions secrets (production)
- Apps Script backend deployed as a Web App (local file `admin-auth/Code.gs`, not in Git)

CMS tabs (Announcements, Course_Participation, Software, Courses, Tutorial_Videos, Publications, Gallery, Training, Admin_Apps) are edited via the admin panel. Public pages fetch live data with localStorage caching (10 min TTL) and fall back to local data if unavailable.

## License

Private project. All rights reserved.