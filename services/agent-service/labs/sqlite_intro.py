import sqlite3

connection = sqlite3.connect("labs/demo.db")

connection.execute(
    "CREATE TABLE IF NOT EXISTS bookings (day TEXT, time TEXT, patient_name TEXT)"
)

connection.execute(
    "INSERT INTO bookings (day, time, patient_name) VALUES (?, ?, ?)",
    ("saturday", "6:15 PM", "Karthik"),
)

connection.commit()

rows = connection.execute("SELECT day, time, patient_name FROM bookings").fetchall()
print(rows)
connection.close()