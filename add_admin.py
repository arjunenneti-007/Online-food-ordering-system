import sqlite3

conn = sqlite3.connect("database.db")
conn.execute("INSERT INTO users (username, password, role) VALUES ('admin','admin','admin')")
conn.commit()
conn.close()

print("Admin added")