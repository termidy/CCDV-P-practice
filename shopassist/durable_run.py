import json
import os
import signal
import sys
import uuid
from dotenv import load_dotenv
from anthropic import Anthropic
import store

load_dotenv()
client = Anthropic()

MODEL = "claude-haiku-5-5"
CUSTOMER = "dana.reyes@example.com"
ORDERS = {"A-2101": 649, "A-2102": 189, "A-2103": 312,
          "A-2104": 95, "A-2105": 74}
STEPS = ["return", "refund", "email"]
ARGS = sys.argv[1:]
CRASH = ARGS[0].removeprefix("--crash=") if ARGS else ""
CHECKPOINT = "checkpoint.json"


def crash(moment):
    if moment == CRASH:
        print("  crash:", moment)
        os.kill(os.getpid(), signal.SIGKILL)


def write_email(facts):
    response = client.messages.create(
        model=MODEL,
        max_tokens=300,
        output_config={"effort": "low"},
        messages=[{"role": "user", "content":
                   "Write a three-sentence email to the customer"
                   " about their return: " + json.dumps(facts)}],
    )
    return response.content[-1].text


def do(step, done, key=None):
    if step == "return":
        return store.start_return(list(ORDERS), key)
    if step == "refund":
        return store.refund_draft(sum(ORDERS.values()), key)
    facts = {"return": done["return"], "refund": done["refund"],
             "refund waits for": "a person from the support team"}
    return store.send_email(CUSTOMER, write_email(facts), key)


def load():
    if os.path.exists(CHECKPOINT):
        return json.load(open(CHECKPOINT))


def save(state):
    json.dump(state, open(CHECKPOINT, "w"))


def run():
    state = load() or {"run": uuid.uuid4().hex[:6], "done": {}}
    save(state)
    print("run", state["run"], "done:", list(state["done"]))
    for step in STEPS:
        if step in state["done"]:
            print("  skip:", step)
            continue
        crash("before-" + step)
        key = state["run"] + ":" + step
        result = do(step, state["done"], key)
        print(f"  {step}: {result}")
        crash("after-" + step)
        state["done"][step] = result
        save(state)
    os.remove(CHECKPOINT)


if CRASH and not os.path.exists(CHECKPOINT):
    store.reset()     # a resumed run keeps its record
run()
print("store:", store.counts())
