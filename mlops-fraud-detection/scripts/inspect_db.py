import sqlite3
conn = sqlite3.connect("db/fraud_app.db")
for row in conn.execute("SELECT name, sql FROM sqlite_master WHERE type='table'"):
    print(f"TABLE: {row[0]}\n{row[1]}\n")
conn.close()
