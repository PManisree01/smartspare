# Requirement -> data -> what the app must do
| Requirement | Data used | App must build | Tests |
|---|---|---|---|
| Part code, description, compatibility, supplier, price, lead time | parts, compatibility, suppliers | Part page | T15 |
| Past usage, stock, open jobs, machine condition, delivery history | usage_history, inventory, maintenance_jobs, machine_condition, purchase_orders | Data import | - |
| Usable/reserved, open POs | inventory, purchase_orders | usable = on_hand - reserved | T07, T08 |
| 7/30/90-day forecast, baseline, uncertainty | usage_history | Model, recent average, interval | T01-T05 |
| Stock-out date, reorder level and quantity | parts, inventory, purchase_orders, DOC2 | Calculation, dashboard | T06, T31 |
| Edit quantity, draft PO, approval | DOC3 | Draft screen; never sends | T26, T27, T34 |
| Urgent request, delivery/cost/risk comparison | maintenance_jobs, supplier_catalog, suppliers | Urgent form, comparison | T11-T14, T32, T33 |
| Over-inventory HIGH/MEDIUM/LOW, shelf life, criticality | parts, usage_history, purchase_orders, DOC2 | Scoring with reasons and controls | T21-T25 |
| Search by code, name, abbreviation, model, supplier code | parts, machines, supplier_catalog | Embeddings; confirmation step | T15-T20 |
| Supplier performance, price changes, fulfilment | purchase_orders | Supplier scorecard | - |
| Anomalies: spikes, duplicates, stock changes, prices, emergencies | usage_history, parts, stock_transactions, purchase_orders | Flags | T03, T09, T35 |
| What-if | any of the above | Sliders for demand, lead time, quantity | demo |
| Maintenance requests and supplier messages | messages | GenAI extraction | T30 |
| RAG with citations and versions | docs/ (4 topics, urgent v1 and v2) | Retrieve by effective date, cite | T26-T30 |
| Two role-based agents and coordinator | all | Demand agent: usage, inventory, jobs. Procurement agent: catalog, compatibility, POs, docs. Coordinator: human review | - |

Not data (you build or submit these): web app, models, agents, dashboard, architecture diagram, setup instructions, method write-up, actual test results.

Notes: the stock ledger covers 13 weeks with summarised replenishment receipts that are not linked to PO numbers.
Supplier performance has about 3 past orders per part, so compare at supplier level.
