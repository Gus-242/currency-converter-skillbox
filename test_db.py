import os
import sqlite3
import tempfile
import unittest
from datetime import datetime
from unittest.mock import MagicMock, patch

import db


class DBTestCase(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._db_patch = patch.object(db, "DB_NAME", os.path.join(self._tmpdir.name, "test_currency.db"))
        self._db_patch.start()
        db.init_db()
        self.addCleanup(self._db_patch.stop)
        self.addCleanup(self._tmpdir.cleanup)

    def _conn(self):
        return sqlite3.connect(db.DB_NAME)


class TestInitDb(DBTestCase):
    def test_init_db_creates_table(self):
        with self._conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='rates'")
            self.assertIsNotNone(cursor.fetchone())


class TestSaveRate(DBTestCase):
    def test_save_rate_new_record(self):
        db.save_rate(1, "USD", 90.5)
        with self._conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM rates")
            self.assertEqual(cursor.fetchone()[0], 1)

    def test_save_rate_update_existing(self):
        db.save_rate(1, "USD", 90.5)
        db.save_rate(1, "USD", 95.0)
        with self._conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT rate, COUNT(*) FROM rates WHERE id = 1")
            rate, count = cursor.fetchone()
        self.assertEqual(count, 1)
        self.assertEqual(rate, 95.0)

    def test_save_rate_date_format(self):
        db.save_rate(1, "USD", 90.5)
        with self._conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT updated_at FROM rates WHERE id = 1")
            saved_at = cursor.fetchone()[0]
        try:
            datetime.fromisoformat(saved_at)
        except (TypeError, ValueError):
            self.fail("Дата не в формате ISO 8601")

    def test_save_rate_multiple_currencies(self):
        db.save_rate(1, "USD", 90.5)
        db.save_rate(2, "EUR", 99.5)
        db.save_rate(3, "CNY", 12.5)
        with self._conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM rates")
            self.assertEqual(cursor.fetchone()[0], 3)

    def test_save_rate_edge_cases(self):
        db.save_rate(1, "ZERO", 0.0)
        db.save_rate(2, "HUGE", 1e12)
        self.assertEqual(db.get_saved_rate("ZERO"), 0.0)
        self.assertEqual(db.get_saved_rate("HUGE"), 1e12)

    def test_save_rate_database_connection_error(self):
        with patch.object(db.sqlite3, "connect", side_effect=sqlite3.OperationalError("no connection")):
            db.save_rate(1, "USD", 90.5)  # не должно падать

    def test_save_rate_commit_error(self):
        mock_conn = MagicMock()
        mock_conn.commit.side_effect = sqlite3.Error("commit failed")
        with patch.object(db.sqlite3, "connect", return_value=mock_conn):
            db.save_rate(1, "USD", 90.5)  # не должно падать

    def test_save_rate_parameter_types(self):
        db.save_rate(1, "USD", 90)
        db.save_rate(2, "EUR", 99.5)
        self.assertEqual(db.get_saved_rate("USD"), 90.0)
        self.assertEqual(db.get_saved_rate("EUR"), 99.5)

    def test_save_rate_sql_injection_protection(self):
        db.save_rate(1, "USD'); DROP TABLE rates;--", 90.5)
        with self._conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM rates")
            self.assertEqual(cursor.fetchone()[0], 1)  # таблица цела


class TestGetSavedRate(DBTestCase):
    def test_get_saved_rate_success(self):
        db.save_rate(1, "USD", 90.5)
        self.assertEqual(db.get_saved_rate("USD"), 90.5)

    def test_get_saved_rate_default_currency(self):
        db.save_rate(1, "USD", 90.5)
        self.assertEqual(db.get_saved_rate("USD"), 90.5)

    def test_get_saved_rate_nonexistent_currency(self):
        db.save_rate(1, "USD", 90.5)
        self.assertEqual(db.get_saved_rate("GBP"), 0.0)

    def test_get_saved_rate_empty_database(self):
        self.assertEqual(db.get_saved_rate("USD"), 0.0)

    def test_get_saved_rate_multiple_currencies(self):
        db.save_rate(1, "USD", 90.5)
        db.save_rate(2, "EUR", 99.5)
        self.assertEqual(db.get_saved_rate("USD"), 90.5)
        self.assertEqual(db.get_saved_rate("EUR"), 99.5)

    def test_get_saved_rate_case_sensitivity(self):
        db.save_rate(1, "usd", 90.5)
        self.assertEqual(db.get_saved_rate("usd"), 90.5)
        self.assertEqual(db.get_saved_rate("USD"), 0.0)

    def test_get_saved_rate_sql_injection_protection(self):
        db.save_rate(1, "USD", 90.5)
        self.assertEqual(db.get_saved_rate("USD' OR '1'='1"), 0.0)
        with self._conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM rates")
            self.assertEqual(cursor.fetchone()[0], 1)

    def test_get_saved_rate_database_connection_error(self):
        with patch.object(db.sqlite3, "connect", side_effect=sqlite3.OperationalError("no connection")):
            self.assertEqual(db.get_saved_rate("USD"), 0.0)


if __name__ == "__main__":
    unittest.main()
