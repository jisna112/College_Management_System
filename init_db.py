import os
import secrets
import mysql.connector
from werkzeug.security import generate_password_hash
from config import Config


def initialize_database():
    """Create the MySQL database, schema tables, sample data, and initial admin user."""
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        sql_script = f.read()

    conn = mysql.connector.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        autocommit=True,
    )
    cursor = conn.cursor()

    statements = [stmt.strip() for stmt in sql_script.split(";") if stmt.strip()]
    for stmt in statements:
        lines = [line for line in stmt.splitlines() if not line.strip().startswith("--") and line.strip()]
        if not lines:
            continue
        cursor.execute(stmt)

    admin_username = os.environ.get("ADMIN_USERNAME", "admin").strip() or "admin"
    admin_password = os.environ.get("ADMIN_PASSWORD", "").strip()
    generated = False
    if not admin_password:
        admin_password = secrets.token_urlsafe(12)
        generated = True

    admin_hash = generate_password_hash(admin_password)
    cursor.execute(
        f"""
        INSERT INTO `{Config.MYSQL_DATABASE}`.`users` (username, full_name, email, password_hash, role)
        VALUES (%s, %s, %s, %s, 'admin')
        ON DUPLICATE KEY UPDATE password_hash = VALUES(password_hash)
        """,
        (admin_username, "System Administrator", f"{admin_username}@college.edu", admin_hash),
    )

    cursor.close()
    conn.close()
    print(f"Database '{Config.MYSQL_DATABASE}' initialized successfully with sample data.")
    if generated:
        print(f"Created admin user '{admin_username}' with generated password: {admin_password}")
        print("Sign in and change this password from Account & Security, or set ADMIN_PASSWORD in .env.")
    else:
        print(f"Created admin user '{admin_username}' using ADMIN_PASSWORD from environment.")


if __name__ == "__main__":
    initialize_database()
