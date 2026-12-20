from getpass import getpass
from werkzeug.security import generate_password_hash
from app import query
name, pw = input("Username: ").strip(), getpass("New password: ")
if len(pw) >= 6 and query("SELECT 1 FROM users WHERE name=%s", (name,)):
    query("UPDATE users SET password=%s WHERE name=%s", (generate_password_hash(pw), name))
    print("Password changed")
else:
    print("Unknown user, or password shorter than 6 characters")
