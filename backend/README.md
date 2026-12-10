# Visage AI Ensemble Backend

FastAPI + MediaPipe Face Landmarker + OpenCV backend service (`v2.0`) providing facial alignment validation, biometric feature extraction, and scan persistence.

## Requirements

- Python 3.11+
- MediaPipe model asset: `backend/face_landmarker.task`
- Python packages in `requirements.txt` (`fastapi`, `uvicorn`, `pydantic`, `python-multipart`, `mediapipe`, `opencv-python-headless`, `numpy`, `psycopg2-binary`)
- System libraries (packaged in `Dockerfile`): `libgl1`, `libglib2.0-0`, `libgles2`, `libegl1`

## Environment Variables

| Variable | Description | Default |
| --- | --- | --- |
| `DATABASE_URL` | PostgreSQL connection URL (`postgres://` or `postgresql://`) | Local SQLite (`backend/visage_scans.db`) |
| `PORT` | HTTP port used by the Docker container | `8000` |

## API Endpoints

- `GET /` — Service status banner (`Visage AI Core is running`).
- `GET /health` — Readiness probe checking database connectivity and `face_landmarker.task` presence (`200` `{"status": "ok", ...}` or `503` `{"status": "degraded", ...}`).
- `POST /api/v2/analyze/validate_face` — Multipart `image_payload` check (max 10 MB, min `16x16` px) returning `face_detected`, `face_centered`, `forehead_visible`, and optional `face_box`.
- `POST /api/v2/analyze/facial_feature_set` — Multipart form (`user_id` 1–128 chars, `full_name`, `age`, `gender`, finite non-negative `ambient_lux`, non-negative `calibration_index`, and either `image_payload` or `image_base64`, max 10 MB / HTTP `413` on overflow, `400` on invalid base64 or `NO_FACE_DETECTED`) returning `vitals_ai`, `empathic_ai`, and `dermal_health` metrics and persisting the scan.
- `GET /api/v2/admin/records` — Returns paginated scans ordered by `timestamp DESC` (`limit` 1–500, default `100`; `offset` >= 0, default `0`).
- `GET /api/v2/admin/record/{user_id}` — Returns the latest scan for a given `user_id` (`400` on blank or >128-char ID, `404` when not found).

Interactive OpenAPI documentation is available at `/docs`.

## Running Locally

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## Running Tests

```bash
cd backend
python -m unittest discover -s tests -v
```

## Docker

```bash
cd backend
docker build -t visage-backend .
docker run -p 8000:8000 -e PORT=8000 visage-backend
```
