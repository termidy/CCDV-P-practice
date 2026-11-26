# Lab - Where Did It Break: Model, Harness, Tool or Data

Open **`notebook.ipynb`** and work through it from top to bottom.

## What you need to know

This lab runs **offline**. The workspace has no internet, no API key and cannot install packages,
so `shopassist_lab.py` stands in for the Claude API and the `anthropic` Python SDK (anthropic 2.8.0): a
*simulator* built only from Python's standard library. It is not a language model: it computes
each reply by rules from what your request carries, and checks the request the way the API does.

What is real is everything you write: the code in the notebook is the lecture's code. The tools'
waits, the threads and the order the subagents finish in are real too, so a swapped handoff comes
from your code and the clock. The model calls are simulated by rules that follow the course's
recorded runs.

Simulated replies are marked: their id starts with `msg_sim_`, they carry `simulated: true`, and
`explain(response)` says which rule wrote a reply and from what. Take this notebook home, run
`pip install anthropic`, put your key in `ANTHROPIC_API_KEY`, and the same cells call Claude for
real; every check passes there too.

The lab needs no data files: the three tools are functions in the notebook, as in the lecture. `batch()` writes `traces.json` (all sixty traces) and `case.json` (the first failed one) next to the notebook.

## How to check your work

Each task ends with a `check(...)` call. Run the cell, and its last line tells you where you stand:

```
PASS - Read one failed trace layer by layer
```

or `NOT YET - <the task>` with a `Hint:` line under it that says what to change.

## Useful commands

| Call | What it does |
| --- | --- |
| `shopassist_lab.lab_info()` | What runs this notebook: the simulator or the real SDK |
| `explain(response)` | Which rule wrote a simulated reply, the request it read and its usage (no value: the last call) |
| `batch()` | Runs the sixty chats, twenty at a time, and prints the counts |
| `regression()` | Runs the regression case from case.json (no model call) |

## If something goes wrong

A message that starts with **Not yet** tells you what to fix. It names the line, shows it, and
says why in plain words.

- **"line ... still has a blank"** - a blank is still empty. Every `...` has to be replaced with
  the value named in the comment beside it. Fix it, then run the cell again.
- **"A text value goes in quotes"** - a text value lost its quotes: `"low"`, not `low`.
- **"the Claude API answered 400 ..."** (or 404) - the request is not one the API accepts; the
  message says which part and what to change.
- **"Python does not know the name ..."** - a text value without its quotes, or a cell above that
  was skipped. Run the cells in order, from the top.
- **NOT YET** - read the `Hint:` line under it; it names the thing to change.
- **Want the details?** `explain()` shows the full traceback of the last short message.
- **Nothing happens** - run the setup cell at the top first, then go on from there.
