import sqlite3

conn = sqlite3.connect("app.db")
cursor = conn.cursor()

try:
    cursor.execute("ALTER TABLE settings ADD COLUMN object_confidence REAL DEFAULT 0.5")
    conn.commit()
    print("Column added successfully.")
except sqlite3.OperationalError as e:
    print("Skipped (likely already exists):", e)

conn.close()