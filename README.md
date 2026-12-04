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
