import json
import time
import anthropic
from dotenv import load_dotenv
from anthropic import Anthropic
from long_run import long_run

load_dotenv()
client = Anthropic(max_retries=0)

MODEL = "claude-sonnet-5-5"
PRICE = {"in": 2.00, "out": 10.00}
POLICY = open("policy.txt").read()

CASES = [
    {"name": "policy summary", "max_tokens": 150,
     "messages": [{"role": "user", "content":
                   "Sum up this policy in five short points:\n"
                   + POLICY}]},
    {"name": "rate limit (simulated)", "max_tokens": 300,
     "simulate": "429",
     "messages": [{"role": "user", "content":
                   "In one sentence: how do I start a return?"}]},
    {"name": "refusal (simulated)", "max_tokens": 300,
     "simulate": "refusal",
     "messages": [{"role": "user", "content":
                   "In one sentence: do you sell gift cards?"}]},
    {"name": "long run", "max_tokens": 2000,
     "messages": long_run()},
]
busy_until = 0


def send(case, max_tokens, messages=None):
    global busy_until
    if case.get("simulate") == "429":
        if busy_until == 0:
            busy_until = time.time() + 2
        if time.time() < busy_until:
            return {"status": 429, "wait": 2}
    try:
        r = client.messages.create(
            model=MODEL,
            max_tokens=max_tokens,
            output_config={"effort": "low"},
            messages=messages or case["messages"],
        )
    except anthropic.APIStatusError as e:
        wait = e.response.headers.get("retry-after", 2)
        return {"status": e.status_code, "wait": float(wait),
                "error": e.body["error"]["message"]}
    cost = (r.usage.input_tokens * PRICE["in"]
            + r.usage.output_tokens * PRICE["out"]) / 1_000_000
    stop = r.stop_reason
    if case.get("simulate") == "refusal":
        stop = "refusal"
    return {"status": 200, "stop": stop, "cost": cost}


def outcome(result):
    if result["status"] == 200:
        return result["stop"]
    return str(result["status"])


def one_path(case):
    tries, cost = 0, 0
    for attempt in [1, 2, 3, 4]:
        result = send(case, case["max_tokens"])
        tries += 1
        cost += result.get("cost", 0)
        if outcome(result) == "end_turn":
            break
    return outcome(result), tries, cost


def window_full(result):
    if outcome(result) == "model_context_window_exceeded":
        return True
    error = result.get("error", "")
    return error.startswith("prompt is too long")


def trim(messages):
    old = len(messages) - 6
    short = []
    for i, m in enumerate(messages):
        if 0 < i < old and m["role"] == "user":
            block = m["content"][0]
            order = json.loads(block["content"])
            note = order["order_id"] + ": " + order["status"]
            m = {"role": "user", "content": [
                {"type": "tool_result", "content": note,
                 "tool_use_id": block["tool_use_id"]}]}
        short.append(m)
    return short


def branch(case):
    result = send(case, case["max_tokens"])
    tries, cost = 1, result.get("cost", 0)
    if outcome(result) == "429":
        time.sleep(result["wait"])
        result = send(case, case["max_tokens"])
        tries += 1
    elif outcome(result) == "max_tokens":
        result = send(case, case["max_tokens"] * 4)
        tries += 1
    elif window_full(result):
        short = trim(case["messages"])
        result = send(case, case["max_tokens"], short)
        tries += 1
    elif outcome(result) == "refusal":
        return "safety path", tries, cost
    if tries == 2:
        cost += result.get("cost", 0)
    return outcome(result), tries, cost


RUNS = [1, 2, 3]
PATHS = {"one path": one_path, "branch": branch}
totals = {"one path": [], "branch": []}
for run in RUNS:
    for name in PATHS:
        print(f"run {run}, {name}:")
        spent, done = 0, 0
        for case in CASES:
            busy_until = 0
            end, tries, cost = PATHS[name](case)
            print(f"  {case['name']:24} {end:12}"
                  f" tries: {tries}  ${cost:.4f}")
            spent += cost
            if end in ["end_turn", "safety path"]:
                done += 1
        print(f"  {done} of 4 handled, ${spent:.3f}")
        totals[name].append(spent)

for name in totals:
    spent = totals[name]
    print(f"{name:9} mean ${sum(spent) / 3:.3f}"
          f"  from ${min(spent):.3f} to ${max(spent):.3f}")
