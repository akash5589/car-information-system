import sqlite3
import os

db_path = "backend/cars.db"
if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN membership_expires_at TEXT")
        conn.commit()
        print("Database schema updated successfully.")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("Column already exists.")
        else:
            print(f"Error updating schema: {e}")
    conn.close()
else:
    print("Database not found.")
