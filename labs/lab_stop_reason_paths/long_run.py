"""The history of a long run with no context controls: the order
subagent looked up 105 orders, and every tool result, with its full
tracking history, stayed in the messages. About 1.06 million tokens:
more than the context window holds."""
import json
import random

STEPS = ["placed", "packed", "shipped", "in transit", "delivered"]


def lookup(n):
    rng = random.Random(n)
    status = rng.choice(STEPS)
    done = STEPS[:STEPS.index(status) + 1]
    events = []
    for k in range(260):
        step = done[k * len(done) // 260]
        events.append({"time": f"2026-11-{1 + k // 12:02d}T"
                               f"{k % 12 + 8:02d}:{k % 60:02d}:00Z",
                       "event": step,
                       "place": f"hub {rng.randint(100, 999)}"})
    return {"order_id": f"ORD-{12345000 + n}",
            "customer": f"CUS-{1001 + n}",
            "status": status,
            "items": rng.randint(1, 4),
            "events": events}


def long_run(lookups=105):
    messages = [{"role": "user",
                 "content": "Check the status of my orders, please."}]
    for n in range(lookups):
        tool_id = f"toolu_{n:04d}"
        messages.append({"role": "assistant", "content": [
            {"type": "tool_use", "id": tool_id, "name": "lookup_order",
             "input": {"order_id": f"ORD-{12345000 + n}"}}]})
        messages.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": tool_id,
             "content": json.dumps(lookup(n))}]})
    messages[-1]["content"].append(
        {"type": "text",
         "text": "How many of the orders you looked up are delivered?"})
    return messages
