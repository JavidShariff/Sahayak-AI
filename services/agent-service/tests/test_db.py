import sqlite3

import pytest

from app import db


def test_database_refuses_double_booking(monkeypatch, tmp_path):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    db.init_db()

    connection = db.get_connection()
    connection.execute(
        "INSERT INTO bookings (day, time, service, patient_name) VALUES (?, ?, ?, ?)",
        ("saturday", "6:15 PM", "cleaning", "Karthik"),
    )
    connection.commit()

    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO bookings (day, time, service, patient_name) VALUES (?, ?, ?, ?)",
            ("saturday", "6:15 PM", "cleaning", "Priya"),
        )
    connection.close()