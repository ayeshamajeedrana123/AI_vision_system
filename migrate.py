import sqlite3

conn = sqlite3.connect("app.db")
cursor = conn.cursor()

try:
    cursor.execute("ALTER TABLE detection_logs ADD COLUMN object_details TEXT")
    conn.commit()
    print("Column added successfully.")
except sqlite3.OperationalError as e:
    print("Skipped (likely already exists):", e)

conn.close()