# Frontend — Skill-Gap Engine Client

React 19 + Vite 8 + Tailwind CSS v4.

## Requires

- **Node.js 20.19+** (Vite 8 minimum)
- npm 10+

## Setup

```bash
cp .env.example .env   # fill in Supabase URL/anon key + API base URL
npm install
npm run dev             # http://localhost:5173
```

## Notes on Tailwind v4

This project uses Tailwind v4's CSS-first configuration — there is no
`tailwind.config.js` or `postcss.config.js`. Styling is configured via the
`@tailwindcss/vite` plugin (see `vite.config.js`) and the `@theme` block in
`src/styles/index.css`, where the custom semantic colors (`strong`,
`improve`, `critical`, `info`) are defined and automatically become
utility classes (`text-strong`, `bg-info`, etc.).

## Folder Guide

```
src/
  pages/        One component per route
  components/   Shared UI pieces (grows in later phases)
  hooks/        useAuth, etc.
  lib/          supabaseClient.js, apiClient.js
  styles/       Tailwind entry (index.css)
```

## Pages Implemented

- `/` Landing
- `/login`, `/register`
- `/onboarding`
- `/dashboard` — profile summary, live Job Readiness Score, skill gap summary, links to all features
- `/curriculum` (Phase 2 — syllabus upload)
- `/roadmap` (Phase 3/6 — generated roadmap, progress tracking, nudge banner)
- `/resume` (Phase 5 — resume upload, evidence-gap warnings, auto-triggers adaptive roadmap update)
- `/skill-gap` (Phase 7 — dedicated skill gap view with course recommendation links)
- `/profile` (Phase 7 — view/edit profile)

All authenticated pages share a top `NavBar` (`src/components/NavBar.jsx`)
except onboarding, which is deliberately full-screen/distraction-free.
