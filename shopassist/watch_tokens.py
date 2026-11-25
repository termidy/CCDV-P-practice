import json
import sys
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from anthropic import Anthropic
from long_run import lookup
from catalog import CATALOG

load_dotenv()
client = Anthropic()

MODEL = "claude-haiku-5-5"
SYSTEM = [{"type": "text", "cache_control": {"type": "ephemeral"},
           "text": "You are ShopAssist's order subagent. Look up"
                   " each order with lookup_order, one at a time."
                   " After each lookup, write one line: the order"
                   " ID and its status. Then answer in two"
                   " sentences."}]
LOOKUP = {"name": "lookup_order",
          "description": "One order: status and tracking.",
          "input_schema": {"type": "object", "properties": {
              "order_id": {"type": "string"}}}}
ALL = [LOOKUP] + CATALOG
ORDERS = [f"ORD-{12345000 + n}" for n in range(6)]
ASK = "Which of these orders are delivered? " + ", ".join(ORDERS)
RULE = "New rule from the support team: never promise a date."

EDIT = {"edits": [{"type": "clear_tool_uses_20250919",
                   "trigger": {"type": "input_tokens",
                               "value": 40000},
                   "keep": {"type": "tool_uses", "value": 2},
                   "clear_at_least": {"type": "input_tokens",
                                      "value": 20000}}]}
COMPACT = {"edits": [{"type": "compact_20260112",
                      "trigger": {"type": "input_tokens",
                                  "value": 50000}}]}
SEARCH = {"type": "tool_search_tool_bm25_20251119",
          "name": "tool_search_tool_bm25"}
DEFERRED = [dict(tool, defer_loading=True) for tool in CATALOG]

WAYS = {
    "plain": dict(tools=ALL),
    "edit": dict(tools=ALL, context_management=EDIT,
                 betas=["context-management-2025-06-27"]),
    "compact": dict(tools=ALL, context_management=COMPACT,
                    betas=["compact-2026-01-12"]),
    "search": dict(tools=[SEARCH, LOOKUP] + DEFERRED),
    "rule-top": dict(tools=ALL, rule="top"),
    "rule-mid": dict(tools=ALL, rule="mid"),
}


def run(name, tools, betas=[], rule=None, quiet=False, **more):
    system, sent = list(SYSTEM), 0
    messages = [{"role": "user", "content": ASK}]
    for turn in range(1, 15):
        response = client.beta.messages.create(
            model=MODEL, max_tokens=2000, betas=betas,
            output_config={"effort": "low"}, system=system,
            tools=tools, messages=messages,
            tool_choice={"type": "auto",
                         "disable_parallel_tool_use": True},
            cache_control={"type": "ephemeral"}, **more)
        read = response.usage.cache_read_input_tokens
        wrote = response.usage.cache_creation_input_tokens
        window = response.usage.input_tokens + read + wrote
        sent += window
        if not quiet:
            print(f"{name} turn {turn}: window {window:,},"
                  f" from cache {read:,}, written {wrote:,}")
        messages.append({"role": "assistant",
                         "content": response.content})
        if response.stop_reason != "tool_use":
            break
        call = [b for b in response.content
                if b.type == "tool_use"][0]
        order = lookup(int(call.input["order_id"][-2:]))
        messages.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": call.id,
             "content": json.dumps(order)}]})
        if turn == 3 and rule == "top":
            system.append({"type": "text", "text": RULE})
        if turn == 3 and rule == "mid":
            messages.append({"role": "system", "content": RULE})
    return turn, sent


def three(names):
    with ThreadPoolExecutor(12) as pool:
        jobs = {name: [pool.submit(run, name, quiet=True,
                                   **WAYS[name]) for _ in range(3)]
                for name in names}
    for name, runs in jobs.items():
        turns = [job.result()[0] for job in runs]
        sent = [job.result()[1] // 1000 for job in runs]
        print(f"{name}: turns {turns}, sent in thousands {sent}")


if sys.argv[1] == "three":
    three(["plain", "edit", "compact", "search"])
for name in sys.argv[1:]:
    if name in WAYS:
        run(name, **WAYS[name])
