import asyncio
import os
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

from fastapi import HTTPException, Response

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

# Stub api.ml_engine so route/health tests run without heavy MediaPipe/OpenCV binaries
if "api.ml_engine" not in sys.modules:
    ml_stub = types.ModuleType("api.ml_engine")
    ml_stub.process_image = MagicMock(return_value={
        "vitals_ai": {
            "heart_rate": 72.0,
            "hrv": 60.0,
            "breathing_rate": 14.0,
            "blood_pressure": "120/80",
            "stress_index": 20.0,
        },
        "empathic_ai": {
            "dominant_emotion": "Neutral / Guarded",
            "vocal_tone_stress": 15.0,
            "sentiment_score": 65.0,
            "trust_index": 80.0,
        },
        "dermal_health": {
            "skin_tone_hex": "#8d5524",
            "fitzpatrick_type": "IV",
            "melanin_index": 45.0,
        },
    })
    ml_stub.validate_face_fast = MagicMock(return_value={
        "face_detected": True,
        "face_centered": True,
        "forehead_visible": True,
        "face_box": {"x": 0.2, "y": 0.2, "width": 0.5, "height": 0.5},
    })
    sys.modules["api.ml_engine"] = ml_stub

from api import routes  # noqa: E402
import main  # noqa: E402


class FakeUploadFile:
    def __init__(self, data: bytes):
        self._data = data

    async def read(self, size: int = -1) -> bytes:
        if size is None or size < 0:
            return self._data
        return self._data[:size]


class RoutesValidationTests(unittest.TestCase):
    def test_read_bounded_upload_rejects_oversized_payload(self):
        oversized = FakeUploadFile(b"x" * (routes.MAX_IMAGE_BYTES + 1))
        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(routes._read_bounded_upload(oversized))
        self.assertEqual(ctx.exception.status_code, 413)

    def test_read_bounded_upload_allows_within_limit(self):
        payload = FakeUploadFile(b"abc123")
        data = asyncio.run(routes._read_bounded_upload(payload))
        self.assertEqual(data, b"abc123")

    def test_fetch_single_record_rejects_blank_user_id(self):
        with self.assertRaises(HTTPException) as ctx:
            routes.fetch_single_record("   ")
        self.assertEqual(ctx.exception.status_code, 400)

    def test_fetch_single_record_rejects_oversized_user_id(self):
        with self.assertRaises(HTTPException) as ctx:
            routes.fetch_single_record("u" * 129)
        self.assertEqual(ctx.exception.status_code, 400)

    def test_fetch_single_record_returns_404_when_missing(self):
        with patch.object(routes, "get_scan_by_user_id", return_value=None):
            with self.assertRaises(HTTPException) as ctx:
                routes.fetch_single_record("nonexistent")
        self.assertEqual(ctx.exception.status_code, 404)

    def test_analyze_rejects_negative_ambient_lux(self):
        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(
                routes.analyze_facial_features(
                    user_id="user-1",
                    full_name="Test User",
                    age="30",
                    gender="Other",
                    ambient_lux=-5.0,
                    calibration_index=1,
                    image_payload=None,
                    image_base64="AQID",
                )
            )
        self.assertEqual(ctx.exception.status_code, 400)

    def test_analyze_rejects_invalid_base64(self):
        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(
                routes.analyze_facial_features(
                    user_id="user-1",
                    full_name="Test User",
                    age="30",
                    gender="Other",
                    ambient_lux=200.0,
                    calibration_index=1,
                    image_payload=None,
                    image_base64="data:image/jpeg;base64,not!valid!b64",
                )
            )
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertEqual(ctx.exception.detail, "Invalid base64 image payload.")

    def test_analyze_rejects_oversized_base64(self):
        oversized_b64 = "A" * (routes.MAX_BASE64_CHARS + 1)
        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(
                routes.analyze_facial_features(
                    user_id="user-1",
                    full_name="Test User",
                    age="30",
                    gender="Other",
                    ambient_lux=200.0,
                    calibration_index=1,
                    image_payload=None,
                    image_base64=oversized_b64,
                )
            )
        self.assertEqual(ctx.exception.status_code, 413)

    def test_analyze_accepts_whitespace_data_uri_base64_and_persists(self):
        with patch.object(routes, "insert_scan") as insert_mock:
            res = asyncio.run(
                routes.analyze_facial_features(
                    user_id=" user-42 ",
                    full_name="  Jane Doe ",
                    age=" 28 ",
                    gender=" Female ",
                    ambient_lux=350.0,
                    calibration_index=0,
                    image_payload=None,
                    image_base64="data:image/jpeg;base64,AQI\n D",
                )
            )
        self.assertEqual(res.status, "success")
        self.assertTrue(res.analysis_id.startswith("req-user--"))
        insert_mock.assert_called_once()
        self.assertEqual(insert_mock.call_args.args[0], "user-42")
        self.assertEqual(insert_mock.call_args.args[4], b"\x01\x02\x03")

    def test_validate_face_handles_empty_and_oversized_uploads(self):
        empty_res = asyncio.run(routes.validate_face(FakeUploadFile(b"")))
        self.assertFalse(empty_res.face_detected)

        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(routes.validate_face(FakeUploadFile(b"x" * (routes.MAX_IMAGE_BYTES + 1))))
        self.assertEqual(ctx.exception.status_code, 413)

    def test_fetch_admin_records_forwards_pagination(self):
        with patch.object(routes, "get_all_scans", return_value=[{"user_id": "u1"}]) as list_mock:
            body = routes.fetch_admin_records(limit=25, offset=50)
        list_mock.assert_called_once_with(limit=25, offset=50)
        self.assertEqual(body["count"], 1)

    def test_health_check_returns_503_when_db_unhealthy(self):
        response = Response()
        with patch.object(main, "check_db_health", return_value=False), patch.object(
            main.os.path, "isfile", return_value=True
        ):
            body = asyncio.run(main.health_check(response))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(body["status"], "degraded")

    def test_health_check_returns_503_when_model_missing(self):
        response = Response()
        with patch.object(main, "check_db_health", return_value=True), patch.object(
            main.os.path, "isfile", return_value=False
        ):
            body = asyncio.run(main.health_check(response))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(body, {"status": "degraded", "database": True, "model": False})

    def test_health_check_returns_ok_when_ready(self):
        response = Response()
        with patch.object(main, "check_db_health", return_value=True), patch.object(
            main.os.path, "isfile", return_value=True
        ):
            body = asyncio.run(main.health_check(response))
        self.assertEqual(body, {"status": "ok", "database": True, "model": True})


if __name__ == "__main__":
    unittest.main()
