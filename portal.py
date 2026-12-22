"""Login, roles, part requests and approvals. Active only when DATABASE_URL is set."""
import os, re, secrets, time
from datetime import datetime, timedelta, timezone
import pandas as pd
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error
from flask import Blueprint, abort, redirect, render_template, request, session
from sqlalchemy import create_engine, text

bp = Blueprint("portal", __name__)
ph = PasswordHasher()
URL = os.getenv("DATABASE_URL", "")
for prefix in ("postgres://", "postgresql://"):
    if URL.startswith(prefix):
        URL = "postgresql+psycopg://" + URL[len(prefix):]
db = create_engine(URL, pool_pre_ping=True) if URL else None


def init_db():
    key = "SERIAL PRIMARY KEY" if db.dialect.name == "postgresql" else "INTEGER PRIMARY KEY"
    with db.begin() as c:
        c.execute(text(f"CREATE TABLE IF NOT EXISTS users (id {key}, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, must_change INTEGER NOT NULL DEFAULT 1, failures INTEGER NOT NULL DEFAULT 0, locked_until BIGINT NOT NULL DEFAULT 0)"))
        c.execute(text(f"CREATE TABLE IF NOT EXISTS requests (id {key}, user_id INTEGER NOT NULL, part_code TEXT NOT NULL, quantity INTEGER NOT NULL, urgency TEXT NOT NULL, reason TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Submitted', comment TEXT, decided_by TEXT, decided_at TEXT, created_at TEXT NOT NULL)"))
        c.execute(text(f"CREATE TABLE IF NOT EXISTS audit (id {key}, at TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL)"))


def q(sql, **kw):
    with db.begin() as c:
        r = c.execute(text(sql), kw)
        return [dict(x) for x in r.mappings()] if r.returns_rows else r.rowcount


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def audit(actor, action):
    q("INSERT INTO audit (at, actor, action) VALUES (:t, :a, :x)", t=now(), a=actor, x=action)


def strong(p):
    return len(p) >= 16 and all(re.search(r, p) for r in (r"[A-Z]", r"[a-z]", r"\d", r"[^A-Za-z0-9]"))


def add_user(username, password, role, must_change=1):
    q("INSERT INTO users (username, password_hash, role, must_change) VALUES (:u, :h, :r, :m)",
      u=username, h=ph.hash(password), r=role, m=must_change)


def current_user():
    rows = q("SELECT * FROM users WHERE id=:i AND active=1", i=session.get("uid", 0))
    return rows[0] if rows else None


def guard():
    """Runs before every request, so existing pages and APIs are protected too."""
    if db is None or request.endpoint in ("static", "portal.login", "health"):
        return
    user = current_user()
    if not user:
        return (("Login required", 401) if request.path.startswith("/api/") else redirect("/login"))
    if user["must_change"] and request.path not in ("/password", "/logout"):
        return redirect("/password")
    if user["role"] == "employee" and request.path not in ("/password", "/logout", "/employee", "/api/employee/data", "/api/employee/request"):
        return redirect("/employee") if request.path in ("/", "/portal") else ("Not permitted", 403)


@bp.before_request
def checks():
    if db is None:
        return "Login is not configured. Set DATABASE_URL and SECRET_KEY.", 503
    if request.method == "POST" and not secrets.compare_digest(request.form.get("csrf", "").encode(), session.get("csrf", "-").encode()):
        abort(400, "Form expired. Reload the page.")


def page(view, **kw):
    session.setdefault("csrf", secrets.token_hex(16))
    return render_template("portal.html", view=view, csrf=session["csrf"], me=current_user(), **kw)


@bp.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        rows = q("SELECT * FROM users WHERE username=:u", u=request.form.get("username", ""))
        u = rows[0] if rows else None
        error = "Sign-in failed. After 5 failed attempts an account is locked for 15 minutes."
        if u and u["active"] and u["locked_until"] < time.time():
            try:
                ph.verify(u["password_hash"], request.form.get("password", ""))
                q("UPDATE users SET failures=0 WHERE id=:i", i=u["id"])
                session.clear()
                session.permanent = True
                session["uid"] = u["id"]
                audit(u["username"], "signed in")
                return redirect("/employee" if u["role"] == "employee" else "/portal")
            except Argon2Error:
                n = u["failures"] + 1
                q("UPDATE users SET failures=:f, locked_until=:l WHERE id=:i", f=n % 5,
                  l=int(time.time()) + 900 if n >= 5 else 0, i=u["id"])
                audit(u["username"], "failed sign-in")
    return page("login", error=error)


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect("/login")


@bp.route("/password", methods=["GET", "POST"])
def password():
    u, error = current_user(), None
    if request.method == "POST":
        new = request.form.get("password", "")
        try:
            same = ph.verify(u["password_hash"], new)
        except Argon2Error:
            same = False
        if same or not strong(new):
            error = "Use a new password of 16+ characters with upper, lower, number and symbol."
        else:
            q("UPDATE users SET password_hash=:h, must_change=0 WHERE id=:i", h=ph.hash(new), i=u["id"])
            audit(u["username"], "changed password")
            return redirect("/employee")
    return page("password", error=error)


@bp.route("/portal", methods=["GET", "POST"])
def portal():
    u, message = current_user(), None
    staff = u["role"] in ("admin", "superadmin")
    parts = pd.read_csv(os.path.join(os.path.dirname(__file__), "data", "parts.csv")).part_code.tolist()
    f, action = request.form, request.form.get("action")
    if action == "request":
        qty, urgency, reason = f.get("quantity", type=int), f.get("urgency"), f.get("reason", "").strip()
        if f.get("part") in parts and qty and 0 < qty <= 10000 and urgency in ("Normal", "High", "Emergency") and reason:
            q("INSERT INTO requests (user_id, part_code, quantity, urgency, reason, created_at) VALUES (:u,:p,:n,:g,:r,:t)",
              u=u["id"], p=f["part"], n=qty, g=urgency, r=reason[:500], t=now())
            audit(u["username"], f"requested {qty} x {f['part']}")
            return redirect("/portal")
        message = "Check the part, quantity and reason."
    elif action == "decide" and staff:
        status = f.get("status")
        allowed = {"Submitted": ("Under Review", "Approved", "Rejected"), "Under Review": ("Approved", "Rejected"), "Approved": ("Awaiting Procurement", "Ready for Pickup"), "Awaiting Procurement": ("Ready for Pickup",), "Ready for Pickup": ("Delivered",), "Delivered": ("Closed",)}
        old = [k for k, v in allowed.items() if status in v]
        if not old:
            abort(400)
        done = q("UPDATE requests SET status=:s, comment=:c, decided_by=:b, decided_at=:t WHERE id=:i AND status IN (" + ",".join(f"'{k}'" for k in old) + ") AND user_id<>:me",
                 s=status, c=f.get("comment", "")[:500], b=u["username"], t=now(), i=f.get("id", type=int), me=u["id"])
        if done:
            audit(u["username"], f"set request {f.get('id')} to {status}")
        message = f"Request marked {status}." if done else "That request cannot be changed."
    elif action in ("create", "toggle") and staff:
        boss = u["role"] == "superadmin"
        if action == "create":
            name, role = f.get("username", "").strip().lower(), f.get("role")
            if role not in (("admin", "employee") if boss else ("employee",)):
                abort(403)
            if not re.fullmatch(r"[a-z0-9._-]{3,30}", name) or q("SELECT id FROM users WHERE username=:u", u=name):
                message = "Username is invalid or already taken."
            else:
                temp = "Aa1!" + secrets.token_urlsafe(18)
                add_user(name, temp, role)
                audit(u["username"], f"created {role} {name}")
                message = f"Temporary password for {name} (shown once): {temp}"
        else:
            roles = "('admin','employee')" if boss else "('employee')"
            if q(f"UPDATE users SET active=1-active WHERE id=:i AND role IN {roles}", i=f.get("id", type=int)):
                audit(u["username"], f"enabled or disabled user {f.get('id')}")
    where, args = ("", {}) if staff else ("WHERE r.user_id=:u", {"u": u["id"]})
    rows = q(f"SELECT r.*, u.username FROM requests r JOIN users u ON u.id=r.user_id {where} ORDER BY r.id DESC LIMIT 100", **args)
    for r in rows:
        r["next"] = {"Submitted": ["Under Review", "Approved", "Rejected"], "Under Review": ["Approved", "Rejected"], "Approved": ["Awaiting Procurement", "Ready for Pickup"], "Awaiting Procurement": ["Ready for Pickup"], "Ready for Pickup": ["Delivered"], "Delivered": ["Closed"]}.get(r["status"], [])
    return page("portal", staff=staff, parts=parts, rows=rows, message=message,
                users=q("SELECT id, username, role, active FROM users ORDER BY id") if staff else [],
                log=q("SELECT * FROM audit ORDER BY id DESC LIMIT 30") if staff else [])


def init_app(app):
    app.register_blueprint(bp)
    if db is None:
        return
    app.config.update(SECRET_KEY=os.environ["SECRET_KEY"], SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Strict", SESSION_COOKIE_SECURE=bool(os.getenv("VERCEL")),
                      PERMANENT_SESSION_LIFETIME=timedelta(minutes=30))
    init_db()
    app.before_request(guard)
