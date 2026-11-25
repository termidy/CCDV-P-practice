import json
import statistics
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()
client = Anthropic()

MODEL = "claude-haiku-5-5"
KNOWLEDGE = (open("policy.txt").read() + "\n\nHELP CENTER\n"
             + open("help_center.json").read())
RULES = ("You are ShopAssist. Call lookup for every order the"
         " customer names, all in one turn, and write nothing"
         " before the calls. Then answer in two short"
         " paragraphs.")
ASK = ("Where are my two orders, A-1001 (a jacket) and A-1002"
       " (a lamp)? And how do returns work?")
TOOLS = [{"name": "lookup", "description": "Status of an order.",
          "input_schema": {
              "type": "object", "required": ["id"],
              "properties": {"id": {"type": "string"}}}}]


def lookup(id):
    time.sleep(2.0)
    return {"order": id, "status": "in transit",
            "arrives": "11-28"}


def chat(stream=False, parallel=False, low=False, cold=False):
    top = f"Run {uuid.uuid4()}\n" if cold else ""
    system = [{"type": "text",
               "text": top + RULES + "\n\n" + KNOWLEDGE,
               "cache_control": {"type": "ephemeral"}}]
    messages = [{"role": "user", "content": ASK}]
    start, first, calls = time.time(), None, 0
    while True:
        effort = "low" if low and calls == 0 else "medium"
        ask = dict(model=MODEL, max_tokens=2000, system=system,
                   tools=TOOLS, messages=messages,
                   output_config={"effort": effort})
        if stream:
            with client.messages.stream(**ask) as s:
                for text in s.text_stream:
                    first = first or time.time()
                response = s.get_final_message()
        else:
            response = client.messages.create(**ask)
        if calls == 0:
            first_call = time.time() - start
        uses = [b for b in response.content
                if b.type == "tool_use"]
        if not uses:
            break
        calls += len(uses)
        if parallel:
            with ThreadPoolExecutor(len(uses)) as pool:
                found = list(pool.map(
                    lambda u: lookup(**u.input), uses))
        else:
            found = [lookup(**u.input) for u in uses]
        messages += [
            {"role": "assistant", "content": response.content},
            {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": u.id,
                 "content": json.dumps(f)}
                for u, f in zip(uses, found)]}]
    end = time.time()
    return {"first token": (first or end) - start,
            "total": end - start, "first call": first_call}


def spread(name, runs):
    line = f"{name:<11}"
    for key in ("first token", "total", "first call"):
        x = [r[key] for r in runs]
        line += (f"  {key} {statistics.mean(x):.1f}"
                 f" ({min(x):.1f}-{max(x):.1f})")
    print(line)


WAYS = {"plain": {},
        "stream": {"stream": True},
        "parallel": {"stream": True, "parallel": True},
        "low-effort": {"stream": True, "parallel": True,
                       "low": True},
        "cold-cache": {"stream": True, "parallel": True,
                       "low": True, "cold": True}}

names = sys.argv[1:] or list(WAYS)
with ThreadPoolExecutor(15) as pool:
    jobs = {n: [pool.submit(chat, **WAYS[n]) for _ in range(3)]
            for n in names}
for n in names:
    spread(n, [j.result() for j in jobs[n]])
