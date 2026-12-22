
from flask import Flask, render_template, jsonify, request
from datetime import date
import math
import numbers

# =========================================================
# BACKEND IMPORTS
# =========================================================

from core.analytics import get_analytics

from core.forecasting import (
    get_all_forecasts,
    get_forecast_summary
)

from core.inventory import (
    get_inventory_overview,
    get_all_inventory,
    get_part_inventory
)

from core.suppliers import (
    get_all_suppliers,
    get_supplier,
    get_supplier_summary
)

from core.anomalies import (
    get_all_anomalies,
    get_anomaly_summary,
    get_part_anomalies
)

from core.simulation import (
    get_all_simulations,
    get_scenario_names,
    get_scenario_results,
    get_part_simulations,
    get_simulation_summary
)

from core.search import search_spare_parts

from core.rag import (
    retrieve_policy_chunks,
    get_policy_sources
)

from agents.coordinator import run_coordinator


# =========================================================
# FLASK APPLICATION
# =========================================================

app = Flask(__name__)


# =========================================================
# SAFE JSON CONVERSION
# =========================================================

def clean_json_data(data):
    """Convert NaN and Infinity into JSON-safe None values."""

    if isinstance(data, dict):
        return {
            key: clean_json_data(value)
            for key, value in data.items()
        }

    if isinstance(data, (list, tuple)):
        return [clean_json_data(value) for value in data]

    if isinstance(data, numbers.Real) and not isinstance(data, bool):
        if not math.isfinite(float(data)):
            return None

    return data


def safe_jsonify(data, status=200):
    """Return JSON after cleaning non-finite numeric values."""
    return jsonify(clean_json_data(data)), status


# =========================================================
# HOME AND DASHBOARD PAGES
# =========================================================

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/analytics")
def analytics_page():
    return render_template("analytics.html")


@app.route("/api/analytics")
def analytics_api():
    return safe_jsonify(get_analytics())


@app.route("/inventory")
def inventory_page():
    return render_template("inventory.html")


@app.route("/forecasts")
def forecasts_page():
    return render_template("forecasts.html")


@app.route("/suppliers")
def suppliers_page():
    return render_template("suppliers.html")


@app.route("/anomalies")
def anomalies_page():
    return render_template("anomalies.html")


@app.route("/simulation")
def simulation_page():
    return render_template("simulation.html")


@app.route("/search")
def search_page():
    return render_template("search.html")


@app.route("/policies")
def policies_page():
    return render_template("policies.html")


@app.route("/procurement")
def procurement_page():
    return render_template("procurement.html")


# =========================================================
# HEALTH API
# =========================================================

@app.route("/health")
def health():
    return safe_jsonify({
        "status": "success",
        "application": "Predictive Spare Parts AI"
    })


# =========================================================
# FORECASTING APIs
# =========================================================

@app.route("/api/forecasts")
def forecasts_api():
    return safe_jsonify(get_all_forecasts())


@app.route("/api/forecast-summary")
def forecast_summary_api():
    return safe_jsonify(get_forecast_summary())


# =========================================================
# INVENTORY APIs
# =========================================================

@app.route("/api/inventory")
def inventory_api():
    return safe_jsonify(get_all_inventory())


@app.route("/api/inventory-overview")
def inventory_overview_api():
    return safe_jsonify(get_inventory_overview())


@app.route("/api/inventory/<part_code>")
def part_inventory_api(part_code):
    result = get_part_inventory(part_code)

    if result is None:
        return safe_jsonify({
            "status": "error",
            "message": "Part not found"
        }, 404)

    return safe_jsonify(result)


# =========================================================
# SUPPLIER APIs
# =========================================================

@app.route("/api/suppliers")
def suppliers_api():
    return safe_jsonify(get_all_suppliers())


@app.route("/api/supplier-summary")
def supplier_summary_api():
    return safe_jsonify(get_supplier_summary())


@app.route("/api/suppliers/<supplier_id>")
def supplier_details_api(supplier_id):
    result = get_supplier(supplier_id)

    if result is None:
        return safe_jsonify({
            "status": "error",
            "message": "Supplier not found"
        }, 404)

    return safe_jsonify(result)


# =========================================================
# ANOMALY DETECTION APIs
# =========================================================

@app.route("/api/anomalies")
def anomalies_api():
    return safe_jsonify(get_all_anomalies())


@app.route("/api/anomaly-summary")
def anomaly_summary_api():
    return safe_jsonify(get_anomaly_summary())


@app.route("/api/anomalies/part/<part_code>")
def part_anomalies_api(part_code):
    return safe_jsonify(get_part_anomalies(part_code))


# =========================================================
# WHAT-IF SIMULATION APIs
# =========================================================

@app.route("/api/simulations")
def simulations_api():
    return safe_jsonify(get_all_simulations())


@app.route("/api/simulation-summary")
def simulation_summary_api():
    return safe_jsonify(get_simulation_summary())


@app.route("/api/simulation-scenarios")
def simulation_scenarios_api():
    return safe_jsonify(get_scenario_names())


@app.route("/api/simulations/scenario/<scenario_name>")
def scenario_results_api(scenario_name):
    return safe_jsonify(get_scenario_results(scenario_name))


@app.route("/api/simulations/part/<part_code>")
def part_simulations_api(part_code):
    return safe_jsonify(get_part_simulations(part_code))


# =========================================================
# INTELLIGENT SPARE PARTS SEARCH API
# =========================================================

@app.route("/api/search")
def search_api():

    query = request.args.get("q", "").strip()

    try:
        limit = int(request.args.get("limit", 10))
        limit = max(1, min(limit, 50))

    except ValueError:
        return safe_jsonify({
            "status": "error",
            "message": "Limit must be a valid integer."
        }, 400)

    if not query:
        return safe_jsonify({
            "status": "error",
            "message": "Please enter a search query."
        }, 400)

    results = search_spare_parts(query, limit)

    return safe_jsonify({
        "query": query,
        "total_results": len(results),
        "results": results
    })


# =========================================================
# RAG POLICY RETRIEVAL APIs
# =========================================================

@app.route("/api/policies/search")
def policy_search_api():

    query = request.args.get("q", "").strip()
    request_date = request.args.get("date")

    try:
        limit = int(request.args.get("limit", 5))
        limit = max(1, min(limit, 20))

    except ValueError:
        return safe_jsonify({
            "status": "error",
            "message": "Limit must be a valid integer."
        }, 400)

    if not query:
        return safe_jsonify({
            "status": "error",
            "message": "Please enter a policy search query."
        }, 400)

    try:
        results = retrieve_policy_chunks(
            query=query,
            request_date=request_date,
            limit=limit
        )

        return safe_jsonify({
            "query": query,
            "request_date": request_date or date.today().isoformat(),
            "total_results": len(results),
            "results": results
        })

    except (ValueError, TypeError) as error:
        return safe_jsonify({
            "status": "error",
            "message": str(error)
        }, 400)


@app.route("/api/policies/sources")
def policy_sources_api():

    query = request.args.get("q", "").strip()
    request_date = request.args.get("date")

    if not query:
        return safe_jsonify({
            "status": "error",
            "message": "Please enter a policy search query."
        }, 400)

    try:
        results = get_policy_sources(
            query=query,
            request_date=request_date
        )

        return safe_jsonify({
            "query": query,
            "total_sources": len(results),
            "sources": results
        })

    except (ValueError, TypeError) as error:
        return safe_jsonify({
            "status": "error",
            "message": str(error)
        }, 400)


# =========================================================
# MULTI-AGENT PROCUREMENT WORKFLOW API
# =========================================================

@app.route("/api/agent/process", methods=["POST"])
def agent_process_api():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return safe_jsonify({
            "status": "error",
            "message": "Please provide a valid JSON request."
        }, 400)

    message = data.get("message", "").strip()
    request_date = data.get("request_date")

    if not message:
        return safe_jsonify({
            "status": "error",
            "message": "Maintenance request message is required."
        }, 400)

    try:
        result = run_coordinator(
            message=message,
            request_date=request_date
        )

        return safe_jsonify(result)

    except (ValueError, TypeError) as error:
        return safe_jsonify({
            "status": "error",
            "message": str(error)
        }, 400)

    except Exception:
        app.logger.exception("Multi-agent workflow failed.")

        return safe_jsonify({
            "status": "error",
            "message": "The procurement workflow could not be completed."
        }, 500)


import portal

portal.init_app(app)
import employee
employee.init_app(app)


# =========================================================
# APPLICATION ENTRY POINT
# =========================================================

if __name__ == "__main__":
    app.run(debug=True)
