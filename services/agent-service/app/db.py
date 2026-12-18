import sqlite3

DB_PATH = "sahayak.db"


def get_connection() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def init_db() -> None:
    connection = get_connection()
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS bookings (
            day TEXT NOT NULL,
            time TEXT NOT NULL,
            service TEXT NOT NULL,
            patient_name TEXT NOT NULL,
            UNIQUE (day, time)
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS leads (
            name TEXT NOT NULL,
            phone TEXT NOT NULL UNIQUE,
            interest TEXT NOT NULL
        )
        """
    )
    connection.commit()
    connection.close()