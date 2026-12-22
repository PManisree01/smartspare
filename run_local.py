"""LOCAL DEMONSTRATION ONLY: temporary database and throwaway accounts."""
import os, secrets
if os.path.exists("local_demo.db"):
    os.remove("local_demo.db")
os.environ["DATABASE_URL"] = "sqlite:///local_demo.db"
os.environ["SECRET_KEY"] = secrets.token_hex(32)
os.environ.pop("VERCEL", None)
from app import app
import portal
for name, role in (("boss", "superadmin"), ("employee1", "employee")):
    password = "Aa1!" + secrets.token_urlsafe(14)
    portal.add_user(name, password, role, must_change=0)
    print(f"{role}: {name}  password: {password}")
print("Open http://127.0.0.1:5000/login")
app.run()
