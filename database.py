import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "auto_service.db"


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db_connection()

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand TEXT NOT NULL,
            model TEXT NOT NULL,
            year INTEGER NOT NULL,
            plate_number TEXT UNIQUE NOT NULL,
            mileage INTEGER NOT NULL DEFAULT 0,
            owner TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS maintenance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id INTEGER NOT NULL,
            service_type TEXT NOT NULL,
            planned_date TEXT NOT NULL,
            planned_mileage INTEGER,
            status TEXT DEFAULT 'Жоспарланған',
            cost REAL DEFAULT 0,
            description TEXT,
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(id)
        );

        CREATE TABLE IF NOT EXISTS repair_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id INTEGER NOT NULL,
            repair_type TEXT NOT NULL,
            repair_date TEXT NOT NULL,
            mileage INTEGER,
            cost REAL DEFAULT 0,
            description TEXT,
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(id)
        );

        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            notification_date TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(id)
        );
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Деректер базасы сәтті құрылды!")
