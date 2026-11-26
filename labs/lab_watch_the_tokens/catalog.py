"""Forty tool definitions from the platform's other MCP servers
(shipping, billing, returns ...). The order subagent never needs
them for a status question, but they go into every request."""

AREAS = ["shipping", "billing", "returns", "loyalty", "inventory",
         "reviews", "promotions", "accounts"]
VERBS = ["get", "list", "update", "cancel", "export"]
FILTERS = ["store_id", "customer_id", "date_from", "date_to",
           "region", "channel", "status", "cursor"]

CATALOG = []
for area in AREAS:
    for verb in VERBS:
        CATALOG.append({
            "name": f"{verb}_{area}",
            "description": (
                f"{verb.title()} {area} records in the store's {area}"
                f" system. Use it only when the customer asks about"
                f" {area}. It accepts filters by date range, store,"
                " region, channel, customer segment and status, and"
                " returns paged results with cursors, totals and"
                " audit fields for every record."),
            "input_schema": {"type": "object", "properties": {
                f: {"type": "string",
                    "description": f"The {f} filter for {area}."}
                for f in FILTERS}}})
