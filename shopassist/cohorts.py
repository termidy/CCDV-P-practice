import json
import sys
from collections import Counter

FILE = sys.argv[1] if sys.argv[1:] else "traces_week.jsonl"
NOT_NEEDED = "handed off, not needed"
TRACES = [json.loads(line) for line in open(FILE)]
FAILED = [t for t in TRACES if t["outcome"] == NOT_NEEDED]
REST = [t for t in TRACES if t["outcome"] != NOT_NEEDED]


def show(trace):
    print(trace["trace_id"], trace["store"], trace["model"],
          "rounds:", trace["rounds"], "->", trace["outcome"])
    for span in trace["spans"][-3:]:
        print("    span:", span["name"])


def compare(attr, failed=FAILED, rest=REST):
    counts = Counter(t[attr] for t in failed)
    for value, n in counts.most_common(2):
        share = sum(t[attr] == value for t in rest) / len(rest)
        print(f"{attr} {value}: {n/len(failed):.0%} of failures,"
              f" {share:.0%} of the rest")


print(f"{FILE}: {len(TRACES)} traces, {len(FAILED)} failures")
if FILE == "traces_week.jsonl":
    for trace in FAILED[:3]:
        show(trace)
for attr in ["model", "store", "rounds"]:
    compare(attr)
cohort = [t for t in FAILED if t["rounds"] == 10]
normal = [t for t in REST if t["rounds"] < 10]
print(f"cohort: {len(cohort)} failures reached round 10")
for attr in ["help_center_searches", "help_center_prompt"]:
    compare(attr, cohort, normal)
