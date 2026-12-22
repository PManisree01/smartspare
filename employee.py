"""Employee portal data and request submission."""
import secrets
import pandas as pd
from flask import jsonify, render_template, request, session
import portal


def _csv(name):
    return pd.read_csv(f"{portal.os.path.dirname(__file__)}/data/{name}.csv").fillna("")


def data():
    parts = _csv("parts").merge(_csv("inventory"), on="part_code", how="left").fillna(0)
    compat = _csv("compatibility")
    jobs = _csv("maintenance_jobs")
    out = []
    for p in parts.to_dict("records"):
        usable = int(p["on_hand"] - p["reserved"])
        state = "Unavailable" if usable <= 0 else "Low" if usable <= p["reorder_level"] else "Available"
        c = compat[compat.part_code == p["part_code"]]
        out.append({"code": p["part_code"], "name": p["common_name"], "desc": p["description"], "abbr": p["abbreviation"],
                    "crit": p["criticality"], "usable": usable, "reserved": int(p["reserved"]), "state": state,
                    "lead": int(p["lead_days"]), "bin": p["location"],
                    "verified": c[c.status == "Approved"].machine_id.tolist(),
                    "unverified": c[c.status != "Approved"].machine_id.tolist()})
    u = portal.current_user()
    return jsonify(user=u["username"], role=u["role"], parts=out,
                   machines=_csv("machines").to_dict("records"),
                   jobs=jobs[jobs.status == "Open"].to_dict("records"),
                   requests=portal.q("SELECT id, part_code, quantity, urgency, reason, status, comment, decided_at, created_at FROM requests WHERE user_id=:u ORDER BY id DESC", u=u["id"]))


def submit():
    if not secrets.compare_digest(request.headers.get("X-CSRF", "").encode(), session.get("csrf", "-").encode()):
        return jsonify(error="Session expired. Reload the page."), 400
    body = request.get_json(silent=True) or {}
    items, reason = body.get("items"), str(body.get("reason", "")).strip()
    codes = set(_csv("parts").part_code)
    valid = isinstance(items, list) and 0 < len(items) <= 30 and all(
        isinstance(i, dict) and i.get("code") in codes and type(i.get("qty")) is int and 0 < i["qty"] <= 10000 for i in items)
    if not valid or not reason or body.get("urgency") not in ("Normal", "High", "Emergency"):
        return jsonify(error="Check the quantities, urgency and reason."), 400
    u, machine = portal.current_user(), str(body.get("machine", ""))[:10]
    for i in items:
        portal.q("INSERT INTO requests (user_id, part_code, quantity, urgency, reason, created_at) VALUES (:u,:p,:n,:g,:r,:t)",
                 u=u["id"], p=i["code"], n=i["qty"], g=body["urgency"], r=f"[{machine}] {reason}"[:500], t=portal.now())
    portal.audit(u["username"], f"submitted {len(items)} request line(s)")
    return jsonify(ok=True)


def init_app(app):
    def page():
        if portal.db is None:
            return "The employee portal needs DATABASE_URL and SECRET_KEY. To try it locally, run: python run_local.py", 503
        session.setdefault("csrf", secrets.token_hex(16))
        return render_template("employee.html", csrf=session["csrf"])

    app.add_url_rule("/employee", "employee", page)
    if portal.db is not None:
        app.add_url_rule("/api/employee/data", "employee_data", data)
        app.add_url_rule("/api/employee/request", "employee_submit", submit, methods=["POST"])
