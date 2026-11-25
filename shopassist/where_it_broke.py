import json
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()
client = Anthropic()

MODEL = "claude-haiku-5-5"
JACKET, LAMP = "A-1001", "A-1002"
ASK = (f"I want to return my jacket, order {JACKET}. I was also"
       f" charged twice for my lamp, order {LAMP}.")
ROLES = (f"The order subagent checks the jacket, order {JACKET}."
         f" The billing subagent checks the lamp, order {LAMP}.")
FORMAT = {"type": "json_schema", "schema": {
    "type": "object", "additionalProperties": False,
    "required": ["reply", "refund_order"],
    "properties": {
        "reply": {"type": "string"},
        "refund_order": {"enum": [JACKET, LAMP, "none"]}}}}
RUNS = 60


def help_tool():
    return {"article": "Gift returns become store credit."}


def order_tool():
    time.sleep(random.uniform(0.6, 1.2))
    return {"item": "rain jacket", "return": "open until 12-10"}


def billing_tool():
    time.sleep(random.uniform(0.2, 2.0))
    return {"this order": "charged twice, 60 dollars each",
            "refunded": "one charge of 60 dollars"}


TOOLS = {"help center": help_tool, "order": order_tool,
         "billing": billing_tool}


def subagent(name):
    found = TOOLS[name]()
    response = client.messages.create(
        model=MODEL, max_tokens=300,
        output_config={"effort": "low"},
        system=f"You are the {name} subagent. Report these"
               " facts in one sentence, without order numbers.",
        messages=[{"role": "user", "content": json.dumps(found)}])
    report = response.content[-1].text
    return {"from": name, "tool": found, "report": report}


def labels(sent):
    return {one["from"]: one["report"] for one in sent}


def one_run(_):
    with ThreadPoolExecutor(3) as pool:
        jobs = [pool.submit(subagent, name) for name in TOOLS]
        sent = [job.result() for job in as_completed(jobs)]
    received = labels(sent)
    response = client.messages.create(
        model=MODEL, max_tokens=1000,
        output_config={"effort": "low", "format": FORMAT},
        system="You are ShopAssist. " + ROLES + " Reply from the"
               " reports in three sentences at most, and name the"
               " order whose double charge was refunded.",
        messages=[{"role": "user", "content": ASK
                   + "\n\nReports:\n" + json.dumps(received)}])
    answer = json.loads(response.content[-1].text)
    return {"sent": sent, "received": received, "answer": answer}


def where(trace):
    for one in trace["sent"]:
        print(f"tool {one['from']}: {one['tool']}")
    for one in trace["sent"]:
        ok = trace["received"][one["from"]] == one["report"]
        print(f"handoff {one['from']}:", "ok" if ok else "WRONG")
    print("refund on", trace["answer"]["refund_order"])
    print("reply:", trace["answer"]["reply"])


def regression():
    case = json.load(open("case.json"))
    got = labels(case["sent"])
    ok = all(got[one["from"]] == one["report"]
             for one in case["sent"])
    print("regression case:", "passed" if ok else "FAILED")


def batch():
    with ThreadPoolExecutor(20) as pool:
        traces = list(pool.map(one_run, range(RUNS)))
    json.dump(traces, open("traces.json", "w"), indent=1)
    wrong = [t for t in traces
             if t["answer"]["refund_order"] != LAMP]
    print(f"lamp refund missed in {len(wrong)} of {RUNS}")
    swaps = [t for t in traces if any(
        t["received"][one["from"]] != one["report"]
        for one in t["sent"])]
    print(f"handoffs swapped in {len(swaps)} of {RUNS}")
    if wrong:
        json.dump(wrong[0], open("case.json", "w"), indent=1)
        where(wrong[0])


if "test" in sys.argv:
    regression()
else:
    batch()
