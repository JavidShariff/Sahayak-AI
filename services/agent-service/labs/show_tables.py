import sqlite3

connection = sqlite3.connect("sahayak.db")
print(connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall())
connection.close()