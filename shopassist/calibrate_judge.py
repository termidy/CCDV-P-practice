import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()
client = Anthropic()

JUDGE = "claude-haiku-5-5"
RULES = ("You compare two support replies to one customer"
         " question. The better reply is correct by the passage"
         " and tells the customer what to do next."
         " Answer 1 or 2.")
FORMAT = {"type": "json_schema", "schema": {
    "type": "object", "additionalProperties": False,
    "required": ["better"],
    "properties": {"better": {"enum": ["1", "2"]}}}}
PAIRS = json.load(open("pairs.json"))
BAR = {"agree": 0.85, "kappa": 0.6}


def judge(pair, swap=False):
    one, two = pair["first"], pair["second"]
    if swap:
        one, two = two, one
    response = client.messages.create(
        model=JUDGE, max_tokens=400,
        output_config={"effort": "low", "format": FORMAT},
        system=RULES,
        messages=[{"role": "user", "content":
                   f"Question: {pair['question']}\n"
                   f"Passage: {pair['passage']}\n\n"
                   f"Reply 1: {one}\n\nReply 2: {two}"}])
    picked = json.loads(response.content[-1].text)["better"]
    if swap:
        return "second" if picked == "1" else "first"
    return "first" if picked == "1" else "second"


def kappa(a, b):
    n = len(a)
    seen = sum(x == y for x, y in zip(a, b)) / n
    chance = sum(a.count(k) / n * b.count(k) / n
                 for k in ("first", "second", "tie"))
    return (seen - chance) / (1 - chance)


def score(name, verdicts):
    labels = [p["label"] for p in PAIRS]
    agree = sum(v == l for v, l in zip(verdicts, labels))
    k = kappa(verdicts, labels)
    ok = agree / len(PAIRS) >= BAR["agree"] and k >= BAR["kappa"]
    print(f"{name}: agree {agree} of {len(PAIRS)}, kappa {k:.2f}",
          "-> meets the bar" if ok else "-> below the bar")
    missed = Counter(p["kind"] for p, v in zip(PAIRS, verdicts)
                     if v != p["label"])
    print("  missed:", dict(missed))


with ThreadPoolExecutor(20) as pool:
    once = list(pool.map(judge, PAIRS))
    swapped = list(pool.map(lambda p: judge(p, True), PAIRS))
score("one order", once)
flips = [a for a, b in zip(once, swapped) if a != b]
print(f"winner flips in {len(flips)} of {len(PAIRS)};",
      f"picked the one it read first: {flips.count('first')}")
both = [a if a == b else "tie" for a, b in zip(once, swapped)]
score("both orders", both)
