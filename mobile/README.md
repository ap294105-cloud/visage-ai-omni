# Visage AI Mobile & Web Client

Universal Expo (React Native + Expo Router) client for Visage AI, supporting iOS, Android, and static web export.

## App Routes (`src/app/`)

- `/` (`index.tsx`) — Landing page with 3D Three.js canvas on web and 5-stream overview.
- `/scan` (`scan.tsx`) — Subject intake form (`fullName`, `age`, `gender`), QR handoff on desktop web, and backend scan polling.
- `/capture` (`capture.tsx`) — Front-camera alignment checks (`validate_face` on web, `LightSensor` check on native when available) and 30-second biometric capture (`facial_feature_set`).
- `/result` (`result.tsx`) — Vitals AI, Empathic AI, and Dermal Health report view with web PDF/image export (`html2canvas` + `jspdf`).
- `/admin` (`admin.tsx`) — Authenticated subject intelligence database viewer backed by `/api/v2/admin/records`.

## Environment Variables

Configure via `mobile/.env` or EAS/Netlify build settings:

| Variable | Description | Default |
| --- | --- | --- |
| `EXPO_PUBLIC_API_URL` | FastAPI backend base URL | `https://visage-backend.onrender.com` |
| `EXPO_PUBLIC_ADMIN_ID` | Admin login ID for `/admin` | _(required to sign in)_ |
| `EXPO_PUBLIC_ADMIN_PASSWORD` | Admin password for `/admin` | _(required to sign in)_ |

## Local Development

```bash
cd mobile
npm install
python3 patch_jspdf.py
npx expo start
```

## Available Scripts & Builds

- `npm start` — Start Expo dev server.
- `npm run web` — Start Expo web target (`expo start --web`).
- `npm run android` / `npm run ios` — Build and run native dev builds.
- `npm run lint` — Run `expo lint`.
- **Static Web Export (Netlify)**: Configured in the repository root `netlify.toml` (`npm install && python3 patch_jspdf.py && npx expo export -p web`, publishing `dist`). `patch_jspdf.py` patches `node_modules/jspdf/dist` for Metro/Expo bundling compatibility.
- **Android APK Preview**: Configured in `eas.json` under the `preview` build profile.
