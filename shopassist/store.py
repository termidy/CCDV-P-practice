"""The store's services, simulated for the practice: returns,
refund drafts and emails. Every action is written to store.json,
so we can count what really happened. A key seen before does
nothing new and returns the first result."""
import json
import os

FILE = "store.json"
EMPTY = {"returns": [], "refunds": [], "emails": [], "keys": {}}


def load():
    if not os.path.exists(FILE):
        return json.loads(json.dumps(EMPTY))
    return json.load(open(FILE))


def reset():
    json.dump(EMPTY, open(FILE, "w"), indent=1)


def act(kind, prefix, record, key):
    data = load()
    if key in data["keys"]:
        return data["keys"][key]
    record["id"] = prefix + "-" + str(5001 + len(data[kind]))
    data[kind].append(record)
    if key:
        data["keys"][key] = record["id"]
    json.dump(data, open(FILE, "w"), indent=1)
    return record["id"]


def start_return(orders, key=None):
    return act("returns", "RET", {"orders": orders}, key)


def refund_draft(amount, key=None):
    record = {"amount": amount, "waits for": "a person"}
    return act("refunds", "REF", record, key)


def send_email(to, text, key=None):
    return act("emails", "EM", {"to": to, "text": text}, key)


def counts():
    data = load()
    return ", ".join(f"{kind} {len(data[kind])}"
                     for kind in ["returns", "refunds", "emails"])
