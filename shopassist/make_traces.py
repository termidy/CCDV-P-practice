"""Writes two simulated weeks of ShopAssist traces (traces_week.jsonl
and traces_after.jsonl), in the shape of our spans' attributes. The
traces are simulated: no real customer is in them."""
import json
import random


def trace(rng, n, week, failing, after):
    day = rng.randint(1, 7)
    prompt = ("v14" if after else "v13" if day >= 4 else "v12")
    if failing:
        prompt = "v14" if after else ("v13" if rng.random() < 0.88
                                      else "v12")
    cohort = failing and rng.random() < (0.3 if after else 0.72)
    searches = rng.randint(6, 9) if cohort else rng.randint(1, 2)
    rounds = 10 if cohort else rng.randint(2, 7 if not failing else 9)
    if not failing and rng.random() < 0.006:
        rounds = 10
    store = ("store-03" if rng.random() < 0.25
             else f"store-{rng.randint(1, 20):02d}")
    model = "claude-sonnet-5-5" if rng.random() < 0.9 else "claude-haiku-5-5"
    outcome = ("handed off, not needed" if failing else
               "handed off, needed" if rng.random() < 0.05 else "answered")
    spans = []
    for r in range(1, rounds + 1):
        spans.append({"name": "coordinator round", "round": r})
        if r <= searches:
            spans.append({"name": "help-center subagent", "round": r})
    if rounds == 10:
        spans.append({"name": "loop limit: hand to a person"})
    return {"trace_id": f"{week}-{n:04d}", "day": day, "store": store,
            "model": model, "help_center_prompt": prompt,
            "rounds": rounds, "help_center_searches": searches,
            "outcome": outcome, "spans": spans}


for name, after, failures in [("traces_week.jsonl", False, 62),
                              ("traces_after.jsonl", True, 14)]:
    rng = random.Random(name)
    rows = [trace(rng, n, "after" if after else "week", n < failures, after)
            for n in range(500)]
    rng.shuffle(rows)
    with open(name, "w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    print(name, len(rows), "traces")
