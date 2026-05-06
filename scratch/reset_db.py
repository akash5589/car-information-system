import sqlite3
import os

db_path = "backend/cars.db"
if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    # Delete all cars to force re-seed
    cursor.execute("DELETE FROM cars")
    conn.commit()
    conn.close()
    print("Database cars cleared for re-seeding.")
else:
    print("Database not found.")
