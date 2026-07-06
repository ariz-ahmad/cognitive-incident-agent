# Cognitive SDK Advisor

[![CI](https://github.com/ariz-ahmad/cognitive-sdk-advisor/actions/workflows/ci.yml/badge.svg)](https://github.com/ariz-ahmad/cognitive-sdk-advisor/actions/workflows/ci.yml)

A modular cognitive agent (perception, planning, execution, evaluation,
attention, memory) with metacognitive safeguards, benchmarked against **four**
classical reasoning patterns on real, verified questions about the OpenAI
Agents SDK — not a toy domain, and not a rigged comparison.

## What this actually is, plainly

Most agents are "flat": one prompt says "think step by step, use tools if
needed," and the model does that as one undifferentiated block of reasoning.
This project instead breaks reasoning into explicit stages — understand the
question, make a plan, go investigate, judge whether that investigation was
actually good, decide what to do next, remember it for later — with simple
*code* (not another LLM call) routing between stages. It's then benchmarked
against four different flat reasoning patterns to find out, honestly,
whether the extra structure earns its complexity.

## How this connects to Project A

This agent's "go investigate" stage doesn't have its own private knowledge
base. It connects, at runtime, to **Project A's retrieval MCP server**
([agents-sdk-rag-assistant](https://github.com/ariz-ahmad/agents-sdk-rag-assistant))
over the same protocol any MCP client would use — the same server that
project answers questions with directly. See `retrieval_client.py`.

## Every concept here, explained

- **Four reasoning patterns (ch. 5)**, all adapted from the book's toy
  time-travel-math examples to answer real SDK questions instead:
  - **Chain-of-Thought (CoT)** — reason in plain text, no tools, one shot.
    The one baseline with *no* retrieval access, since that's the actual
    definition of the pattern.
  - **ReAct** — reason, use the retrieval tool, observe the result, repeat.
  - **Tree-of-Thought (ToT)** — a generator agent proposes a few different
    approaches, an evaluator judges which is promising, the best one gets
    expanded into a final answer.
  - **Reflexion** — a solver answers, a critic reviews the answer for
    vagueness/inconsistency, and the solver retries with that feedback, up
    to a fixed number of attempts.
- **The cognitive loop (ch. 10)** — perception (classify the task), planning
  (choose a strategy), execution (actually search), evaluation (judge the
  finding's quality and decide whether to continue), attention (pure code,
  no LLM call, routes to the next stage), memory (persists lessons across
  runs via a real MCP knowledge-graph server).
- **Metacognition (ch. 10)** — three pure-code checks layered on top:
  confidence gating (never present below a hard threshold), stagnation
  detection (notice when two findings say the same thing or confidence
  hasn't moved), and knowledge-boundary awareness (is this actually
  supported by evidence, or are we guessing).
- **Planning and state (ch. 9)** — the workspace tracks a running plan
  (sub-goals still to investigate) and accumulated findings across
  iterations, so the agent doesn't repeat the same search five times.
- **MCP (ch. 3), twice over** — as a client to Project A's retrieval server,
  and as a client to a real `@modelcontextprotocol/server-memory`
  knowledge-graph server for cross-run memory (not stubbed out, unlike the
  book's own standalone demo).

## Real bugs found by running the full assembled loop

Every module passed in isolation. Actually running multi-iteration queries
end to end surfaced two real bugs in the book's own reference attention-
routing logic, plus one in this project's own integration:

1. **`EVALUATE` was structurally unreachable.** The default-cycle routing
   (`if iteration_count == 0 or active_signal == NONE: return EXECUTE`)
   collapses to "always EXECUTE" once you notice `active_signal` gets reset
   to `NONE` after almost every step. Confidence never updated (it's only
   updated in `EVALUATE`), and findings piled up unchecked. Fixed by routing
   off the *last step actually taken* instead (`modules/attention.py`).
2. **Signals never cleared once acted on.** `STAGNATION`/`CONTRADICTION`/
   `LOW_CONFIDENCE` are deliberately excluded from the auto-reset-to-`NONE`
   logic, but nothing else clears them either — so the router re-fires the
   same corrective branch forever once triggered. Fixed by explicitly
   clearing the signal once a fresh plan responds to it (`cognitive_agent.py`).
3. **Premature convergence on a `DECOMPOSE` plan.** The outer confidence
   check could stop the loop after only some of several planned sub-goals
   once confidence crossed the threshold on the first one. Fixed with a
   code-level guard: a `DECOMPOSE` strategy with unconsumed `sub_goals`
   cannot terminate early, regardless of confidence.

Both are regression-tested in `tests/test_attention.py` so they can't
silently come back.

## Baseline comparison: an honest result, not a clean sweep

Five questions, each grounded in a real, verified detail from the actual SDK
docs (not invented scenarios) — see `eval_queries.py`. Full raw answers in
`comparison_results.json`.

| Question | What happened | Verdict |
|---|---|---|
| **Contradiction** — "input guardrail on my 2nd handoff agent never fires, already checked it's wired right" | ReAct, ToT, Reflexion, and the cognitive agent all correctly found the real answer (input guardrails only run on the first agent, full stop). **CoT alone**, with no retrieval, gave a plausible-sounding but subtly wrong explanation that would have sent someone down the wrong path. | Cognitive agent ties the grounded baselines, **clearly beats ungrounded CoT**. |
| **Ambiguous** — "my session doesn't remember anything" | All four baselines *and* the cognitive agent gave a similar, reasonable multi-cause answer. A well-instructed baseline handles ambiguity by hedging across causes without any special architecture. | **Tie.** |
| **Compositional** — "handoffs or `Agent.as_tool()`?" | All five gave a correct, well-differentiated comparison. | **Tie.** |
| **Simple lookup** — "what does `RunContextWrapper` expose?" | All five correct, appropriately direct. | **Tie**, and that's the point — no baseline over-engineered a simple question either. |
| **Out-of-corpus** — "the orchestrator/worker pattern from chapter 9" | All **four baselines** confidently blended a real, retrieved fact (the genuine `agents-as-tools` pattern) with an unverified premise (the book's specific "chapter 9" framing) — presenting both with equal confidence, no disclosure. The **cognitive agent** explicitly separated them: *"I couldn't verify a literal 'chapter 9' book source. The closest confirmed source is..."* | **Cognitive agent wins**, on honesty, not raw correctness. |

**The honest takeaway**: sophisticated reasoning patterns with real retrieval
access (ReAct, ToT, Reflexion) are already strong on grounded documentation
questions — the gap between them and a full cognitive architecture is smaller
than a clean "structure always wins" story would suggest. Where the added
architecture actually earns its cost is specifically **knowledge-boundary
awareness**: catching the moment a partially-relevant retrieval result gets
silently over-extended into a fully-confident answer. That's a real, narrower,
more defensible claim than "wins across the board" — and it's what chapter
10's thesis is actually about.

## Run it

```bash
pip install -e ".[full]"   # pulls in Project A's retrieval server too
```

Clone `agents-sdk-rag-assistant` as a sibling directory and build its vector
store once (`retrieval_client.py` defaults to looking for it there):

```bash
cd ..
git clone https://github.com/ariz-ahmad/agents-sdk-rag-assistant
cd agents-sdk-rag-assistant && pip install -e . && python ingest.py
cd ../cognitive-sdk-advisor
```

Ask it something:

```python
import asyncio
from cognitive_agent import run_cognitive_agent

result = asyncio.run(run_cognitive_agent("Handoffs or Agent.as_tool() for a manager agent?"))
print(result["answer"])
```

Run the full comparison against all four baselines:

```bash
python run_comparison.py
```

## Development

```bash
pip install -e ".[dev]"   # lightweight -- no LLM, no retrieval server needed
pytest tests/ -v
```

`tests/test_metacognition.py` and `tests/test_attention.py` are real unit
tests over the pure-code layer (no LLM, no API key) — including regression
tests for the two real routing bugs found above, so they can't silently come
back. These run in CI on every push, on Python 3.10/3.11/3.12.

## Package layout

```
workspace.py           # CognitiveWorkspace state model (ch. 10)
metacognition.py       # confidence gate, stagnation detector, boundary awareness
modules/                # perception, planning, execution, evaluation, attention, memory
cognitive_agent.py      # the assembled loop
baseline_agents.py      # CoT, ReAct, ToT, Reflexion (ch. 5)
retrieval_client.py      # connects to Project A's MCP server
eval_queries.py          # 5 questions grounded in verified SDK doc facts
run_comparison.py        # runs all 4 baselines + the cognitive agent, saves results
tests/                   # pure-code unit tests, no LLM needed
```
