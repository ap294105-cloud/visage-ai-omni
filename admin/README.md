# Visage AI Admin Console

Web landing page and operations dashboard for the Visage AI contactless biometric platform, built with React 19, Vite, Tailwind CSS v4, Recharts, and Lucide icons.

## Features

- **Platform Landing View**: Product overview, 5-stream biometric summary, and direct links to the facial scan flow and FastAPI OpenAPI docs (`/docs`).
- **Operations Console View**: Live backend `/health` probe (`Online`, `Degraded`, `Offline (Cached)` with 5s timeout), KPI cards, and interactive Recharts visualizations (`AreaChart` for API latency trace, stacked `BarChart` for consensus success rate).

## Environment Variables

Optional Vite environment variables (configure in `admin/.env` or your hosting provider):

| Variable | Description | Default |
| --- | --- | --- |
| `VITE_SCANNER_URL` | Target URL for the **Scan Face** CTA | `https://visage-ai-omni.netlify.app/scan` |
| `VITE_API_BASE_URL` | Base URL of the FastAPI backend (used for `/docs` link) | `https://visage-backend.onrender.com` |

## Development

```bash
cd admin
npm install
npm run dev
```

## Available Scripts

- `npm run dev` — Start the Vite development server with HMR.
- `npm run build` — Build the production bundle to `admin/dist/`.
- `npm run lint` — Run `oxlint` across the workspace.
- `npm run preview` — Preview the production build locally.
