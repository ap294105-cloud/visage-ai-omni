import os
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import database  # noqa: E402


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "test_visage.db")
        self.patcher = patch.object(
            database,
            "get_connection",
            side_effect=lambda: (sqlite3.connect(self.db_path, timeout=15.0), False),
        )
        self.patcher.start()
        database.init_db()

    def tearDown(self):
        self.patcher.stop()
        self.tmpdir.cleanup()

    def test_insert_and_get_scan_by_user_id_returns_latest(self):
        sample_metrics_1 = {
            "vitals_ai": {"heart_rate": 70.0},
            "empathic_ai": {"dominant_emotion": "Neutral / Guarded"},
            "dermal_health": {"fitzpatrick_type": "III"},
        }
        sample_metrics_2 = {
            "vitals_ai": {"heart_rate": 74.0},
            "empathic_ai": {"dominant_emotion": "Joy / Amusement"},
            "dermal_health": {"fitzpatrick_type": "III"},
        }
        database.insert_scan("user-1", "Alice", "29", "Female", b"img1", sample_metrics_1)
        database.insert_scan("user-1", "Alice", "29", "Female", b"img2", sample_metrics_2)

        latest = database.get_scan_by_user_id("user-1")
        self.assertIsNotNone(latest)
        self.assertEqual(latest["vitals_ai"]["heart_rate"], 74.0)
        self.assertIsNone(database.get_scan_by_user_id("missing-user"))

    def test_get_all_scans_pagination(self):
        for i in range(5):
            database.insert_scan(f"user-{i}", f"User {i}", "30", "Other", b"img", {})

        page_1 = database.get_all_scans(limit=2, offset=0)
        page_2 = database.get_all_scans(limit=2, offset=2)
        self.assertEqual(len(page_1), 2)
        self.assertEqual(len(page_2), 2)
        self.assertNotEqual(page_1[0]["user_id"], page_2[0]["user_id"])

    def test_corrupted_json_columns_fall_back_safely(self):
        conn, _ = database.get_connection()
        try:
            conn.execute(
                """
                INSERT INTO scans (user_id, full_name, age, gender, timestamp, image_base64, vitals_json, empathic_json, dermal_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                ("corrupt-1", "Bob", "40", "Male", "2026-12-08T00:00:00Z", "", "{bad-json", None, "[]"),
            )
            conn.commit()
        finally:
            conn.close()

        row = database.get_scan_by_user_id("corrupt-1")
        self.assertIsNotNone(row)
        self.assertEqual(row["vitals_ai"], {})
        self.assertEqual(row["empathic_ai"], {})
        self.assertEqual(row["dermal_health"], {})

    def test_get_all_scans_clamps_negative_offset_and_zero_limit(self):
        database.insert_scan("u1", "User 1", "25", "Female", b"img", {})
        database.insert_scan("u2", "User 2", "26", "Male", b"img", {})

        rows = database.get_all_scans(limit=0, offset=-10)
        self.assertEqual(len(rows), 1)

    def test_check_db_health_returns_true(self):
        self.assertTrue(database.check_db_health())


if __name__ == "__main__":
    unittest.main()
