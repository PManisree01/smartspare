"""Analytics dashboard data, calculated from the project's CSV files."""
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parent.parent


def _read(path):
    return pd.read_csv(BASE / path)


def get_analytics():
    inv = _read("outputs/inventory_risk_analysis.csv")
    parts = _read("data/parts.csv")
    usage = _read("data/usage_history.csv")
    fc = _read("outputs/demand_forecasts.csv")
    moves = _read("data/stock_transactions.csv")
    orders = _read("data/purchase_orders.csv")
    sim = _read("outputs/what_if_simulation_report.csv")
    cond = _read("data/machine_condition.csv")
    sup = _read("outputs/supplier_performance_analysis.csv")

    out = inv.usable_stock <= 0
    low = ~out & (inv.usable_stock <= inv.reorder_level)
    latest = cond.sort_values("date").groupby("machine_id").tail(1)

    cover = inv[inv.forecast_30_days >= 1].copy()
    cover["days"] = (cover.usable_stock / (cover.forecast_30_days / 30)).round(1)

    moves["month"] = moves.date.str[:7]
    received = moves[moves.type == "Receipt"].groupby("month").qty_change.sum()
    issued = moves[moves.type == "Issue"].groupby("month").qty_change.sum().abs()
    move_months = sorted(set(received.index) | set(issued.index))

    orders["month"] = orders.order_date.str[:7]
    orders["value"] = orders.qty_ordered * orders.unit_price
    spend = orders.groupby("month").value.sum().sort_index()

    normal = sim[sim.scenario == "NORMAL"].merge(parts[["part_code", "unit_price_inr"]], on="part_code")
    estimate = float((normal.suggested_order_qty * normal.unit_price_inr).sum())

    high = inv.part_code.isin(parts[parts.criticality == "High"].part_code)
    short = inv.forecast_30_days > inv.usable_stock + inv.confirmed_incoming

    return {
        "cards": {
            "units": int(inv.on_hand.sum()),
            "reserved": int(inv.reserved.sum()),
            "critical": int((high & (out | low)).sum()),
            "machines": int(latest.condition.isin(["Warning", "Critical"]).sum()),
            "shortages": int(short.sum()),
        },
        "status": {"Above reorder level": int((~out & ~low).sum()), "Low stock": int(low.sum()), "Out of stock": int(out.sum())},
        "history": {p: {"weeks": g.week_start.tolist()[-26:], "qty": g.qty_used.tolist()[-26:]}
                    for p, g in usage.sort_values("week_start").groupby("part_code")},
        "forecast": {r["part_code"]: [r[f"forecast_{d}_days"] for d in (7, 30, 90)]
                     for r in fc.astype(object).where(fc.notna(), None).to_dict("records")},
        "machines": latest.condition.value_counts().to_dict(),
        "stockout": cover.nsmallest(5, "days")[["part_code", "days"]].to_dict("records"),
        "suppliers": sup[["supplier_name", "on_time_rate_pct", "average_quoted_lead_days"]].to_dict("records"),
        "movement": [{"month": m, "received": int(received.get(m, 0)), "consumed": int(issued.get(m, 0))} for m in move_months],
        "spend": [{"month": m, "value": round(float(v), 2)} for m, v in spend.items()],
        "estimate": round(estimate, 2),
    }
