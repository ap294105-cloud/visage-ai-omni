# Visage AI Omni

Contactless facial biometric analysis platform consisting of a FastAPI + MediaPipe backend, an Expo universal mobile/web client, and a React + Vite admin operations console.

## Repository Structure

- [`backend/`](./backend/README.md) — FastAPI (`v2.0`) API server using MediaPipe `face_landmarker.task` and OpenCV to extract Vitals AI, Empathic AI, and Dermal Health metrics, persisted in SQLite or PostgreSQL.
- [`mobile/`](./mobile/README.md) — Expo Router universal app (iOS, Android, and Web) with subject intake (`/scan`), camera capture (`/capture`), report export (`/result`), and subject database viewer (`/admin`).
- [`admin/`](./admin/README.md) — React 19 + Vite + Tailwind CSS v4 landing page and operations metrics dashboard.
- `netlify.toml` — Netlify build configuration exporting `mobile/` as a static web bundle (`mobile/dist`) with SPA fallback redirects.

## Quick Start

### 1. Backend (`http://localhost:8000`)

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Mobile & Web Client

```bash
cd mobile
npm install
python3 patch_jspdf.py
npx expo start
```

Set `EXPO_PUBLIC_API_URL=http://localhost:8000` (and `EXPO_PUBLIC_ADMIN_ID` / `EXPO_PUBLIC_ADMIN_PASSWORD` for `/admin`) when running against a local backend.

### 3. Admin Console

```bash
cd admin
npm install
npm run dev
```

## Deployment

- **Backend**: Containerized with [`backend/Dockerfile`](./backend/Dockerfile) (`python:3.11-slim` + OpenGL/EGL system packages for MediaPipe) and configured for `$PORT` on Render.
- **Web Frontend**: Built and published via [`netlify.toml`](./netlify.toml) (`npm install && python3 patch_jspdf.py && npx expo export -p web`).
- **Android APK**: Configured in [`mobile/eas.json`](./mobile/eas.json) under the `preview` profile.

## Environment Variables

| Service | Variable | Purpose | Default |
| --- | --- | --- | --- |
| Backend | `DATABASE_URL` | PostgreSQL connection URL (`postgres://` or `postgresql://`) | Local SQLite (`backend/visage_scans.db`) |
| Backend | `PORT` | HTTP listening port in Docker | `8000` |
| Mobile / Web | `EXPO_PUBLIC_API_URL` | FastAPI backend base URL | `https://visage-backend.onrender.com` |
| Mobile / Web | `EXPO_PUBLIC_ADMIN_ID` | Admin portal login ID for `/admin` | _(required for `/admin`)_ |
| Mobile / Web | `EXPO_PUBLIC_ADMIN_PASSWORD` | Admin portal password for `/admin` | _(required for `/admin`)_ |
| Admin Console | `VITE_SCANNER_URL` | Target URL for the **Scan Face** CTA | `https://visage-ai-omni.netlify.app/scan` |
| Admin Console | `VITE_API_BASE_URL` | Backend URL for `/health` probe and `/docs` link | `https://visage-backend.onrender.com` |

## Verification & Testing

```bash
# Backend unit tests (routes validation, health probe, database persistence)
cd backend && python -m unittest discover -s tests -v

# Admin console lint and production bundle
cd admin && npm run lint && npm run build

# Mobile/web client lint
cd mobile && npm run lint
```
