"""Builds pairs.json for p0610 from replies.json (written once by Sonnet from the help-center passages of p0407:
a good reply, the same facts with no next step, one wrong fact, and the good reply in other words).
60 pairs: per question one pair with a missing next step, one with a wrong fact, one tie (two equally good replies).
Version 14's reply stands first, version 16's second; which version holds the better reply is seeded at random.
The labels follow the support team's rule (correct by the passage, and a next step); they are written for this
lesson, not collected from people."""
import json
import random
random.seed(16)
R = json.load(open("replies.json"))
pairs = []
for r in R:
    for good, other, kind in [("good", "no_next_step", "no next step"), ("good", "wrong_fact", "wrong fact"),
                              ("good", "good2", "tie")]:
        better_first = random.random() < 0.5
        first, second = (r[good], r[other]) if better_first else (r[other], r[good])
        label = "tie" if kind == "tie" else ("first" if better_first else "second")
        pairs.append({"question": r["question"], "passage": r["passage"], "first": first, "second": second,
                      "label": label, "kind": kind})
random.shuffle(pairs)
json.dump(pairs, open("pairs.json", "w"), indent=1)
print(len(pairs), "pairs:", {k: sum(p["label"] == k for p in pairs) for k in ("first", "second", "tie")})
