import os
import sqlite3
from werkzeug.security import generate_password_hash

name = os.environ.get("ADMIN_NAME")
username = os.environ.get("ADMIN_USERNAME")
password = os.environ.get("ADMIN_PASSWORD")

if not all([name, username, password]):
    raise SystemExit("Administrator environment variables are missing.")

if len(password) < 8:
    raise SystemExit("Administrator password must be at least 8 characters.")

db = sqlite3.connect(os.environ.get("DATABASE_PATH", "abu_unais.db"))

db.execute(
    """INSERT OR IGNORE INTO users
    (full_name, username, password_hash, role)
    VALUES (?, ?, ?, 'admin')""",
    (name, username.lower(), generate_password_hash(password))
)

db.commit()
db.close()

print("Online administrator setup completed.")
