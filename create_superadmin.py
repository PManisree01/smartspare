"""Run once on your own computer, with DATABASE_URL and SECRET_KEY set."""
from getpass import getpass
import portal

assert portal.db is not None, "Set DATABASE_URL first."
portal.init_db()
assert not portal.q("SELECT id FROM users WHERE role='superadmin'"), "A Super Admin already exists."
name = input("Super Admin username: ").strip().lower()
password = getpass("Password (16+, upper, lower, number, symbol): ")
assert portal.strong(password), "Password is too weak."
portal.add_user(name, password, "superadmin", must_change=0)
print("Super Admin created.")
