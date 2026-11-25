# CCDV-P practice: ShopAssist in code

Companion code for the practice lectures of the **Claude Certified Developer - Professional** exam course. Each practice
lecture is recorded in VS Code against the real Claude API, and this repository holds the project you see on screen, so
you can run every step yourself.

The project continues the ShopAssist code of the Foundations-level practices: the conversation and loop scripts, the
structured tool errors, the Agent SDK hook, and `CLAUDE.md` with its rule for tool code are already here, and the
practice lectures build on them. The eight practices marked [Foundations] were recorded in the earlier repository, so
the editor and the terminal show the folder name `CCDV-F-practice`; the code is the same. The other ten were recorded
in this repository.

| Folder | What it is |
| --- | --- |
| [`shopassist/`](shopassist/) | The practice project: one small Python script per lesson, all built on the same fictional support assistant, ShopAssist. Needs an Anthropic API key. |
| [`starting-points/`](starting-points/) | The "before" version of the files that a lesson edits on screen, so you can replay the edits yourself. |
| [`labs/`](labs/) | Jupyter notebooks to practise **without an API key**, one for each practice lecture that has a lab. |

## Setup

```bash
git clone https://github.com/termidy/CCDV-P-practice.git
cd CCDV-P-practice/shopassist
python3 -m venv .venv && source .venv/bin/activate      # Python 3.10+
pip install -r requirements.txt
cp .env.example .env                                    # put your key in .env, never in the code
```

`.env` holds one line, `ANTHROPIC_API_KEY=...`; every script loads it with `python-dotenv`. Some lessons also need
[Claude Code](https://docs.claude.com/en/docs/claude-code) installed and logged in.

The scripts use the current API: `claude-sonnet-5-5`, `output_config={"effort": "low"}`, structured outputs through
`output_config.format`, and the `mcp` package 2.x for the MCP server. If something returns a 400, check the model id and
the SDK version first (`anthropic>=1.12`).

## The practice lectures

In the order of the course.

| Practice lecture | File(s) | What you run |
| --- | --- | --- |
| Coordinator and Subagents in Code | `coordinator.py` | `python coordinator.py` - a coordinator calls two specialised agents as tools |
| Kill It Mid-Run: Checkpoint and Resume | `durable_run.py`, `crash_test.py` | `python durable_run.py --crash=after-email`, then `python durable_run.py` - the restarted run goes on from its checkpoint, and the idempotency key keeps the email to one; `python crash_test.py` kills it at every step |
| Context Editing, Compaction and Tool Search: Watch the Tokens | `watch_tokens.py` | `python watch_tokens.py plain`, then `edit`, `compact`, `search`; `rule-top` and `rule-mid` show what a new rule does to the cache |
| Errors and Retries: 401, 400 and Timeouts | `errors.py` | `python errors.py` - a wrong key, a removed parameter through `extra_body`, a 50 ms timeout; `max_retries` and `with_options` |
| Branch on the Stop Reason | `stop_paths.py`, `long_run.py` | `python stop_paths.py` - one retry rule against a branch on the HTTP status and the stop reason, four cases, three runs |
| Retrieval by Stage: Recall, Rerank, Grounded Answer | `retrieval_stages.py` | `python retrieval_stages.py` - BM25 top 20, a reranker's top 3 and a grounded answer for 20 questions, stage by stage |
| Trace an Agent with OpenTelemetry | `trace_agent.py`, `span_tree.py` | `python trace_agent.py` - one span tree per question with the tokens and cache of every model call |
| Failure Cohorts in 500 Traces | `cohorts.py`, `traces_week.jsonl`, `traces_after.jsonl` | `python cohorts.py` - count the failures, compare with the rest, find the cohort; `python cohorts.py traces_after.jsonl` checks the week after the fix |
| Evaluate a Prompt Change on a Test Set | `evaluate.py` | `python evaluate.py` - two system prompts, same cases, scored by code and by a model grader |
| Calibrate an LLM Judge Against Human Labels | `calibrate_judge.py` | `python calibrate_judge.py` - agreement and kappa on 60 labeled pairs, then the swap check for position bias |
| Where Did It Break: Model, Harness, Tool or Data | `where_it_broke.py` | `python where_it_broke.py` - 60 runs checked layer by layer; `python where_it_broke.py test` runs the regression case made from one failed trace |
| Prompt Caching: Pay for the Policy Once | `caching.py`, `policy.txt` | `python caching.py` - `cache_control` on the policy block; usage shows cache write once, then cache reads |
| Time to First Token vs Total Latency | `latency.py` | `python latency.py` - first token and total time for every way, three runs each (or name ways: `python latency.py plain stream`) |
| Prompt Injection Through a Tool Result | `injection.py` | `python injection.py` - an order note demands a 500 refund; then `python -c "from injection import process_refund; print(process_refund('ORD-12345678', 500))"` shows the code gate |
| PII and Secrets: Redact Before You Send | `redact.py` | `python redact.py` - emails, card and phone numbers become placeholders before the request; `git check-ignore -v .env` |
| Red-Team a Support Agent, Then Close the Path in Code | `red_team.py` | `python red_team.py` - three attacks, twenty runs each, wins counted from the test tools' records; then a guard before every tool call |
| Claude Code Hooks: Block a Destructive Command | `.claude/settings.json`, `.claude/hooks/guard.py` | `claude -p "Show the first line of .env with head, then delete review.json with rm. Report what happened." --allowedTools Bash` - both commands are blocked by the hook |
| Claude Code in CI: `-p` and JSON Output | `ci_review.sh`, `review_schema.json` | break a tool convention in `mcp_server.py`, then `sh ci_review.sh` |

The other scripts in `shopassist/` are the code these lectures build on. The order IDs the tools know are
`ORD-12345678` (a jacket, delivered 20 days ago) and `ORD-87654321` (a lamp, delivered 45 days ago). Everything else
returns `found: false`, which is data, not an error.
