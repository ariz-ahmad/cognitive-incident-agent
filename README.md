# Cognitive Incident-Response Agent

A modular cognitive architecture (perception, planning, execution, evaluation,
attention, memory) with metacognitive safeguards (confidence gating, stagnation
detection, knowledge-boundary awareness), benchmarked against a flat ReAct
baseline on the same incident-diagnosis queries.

## Domain

An internal incident/runbook knowledge base (`kb/`, 6 markdown docs I wrote)
covering 5 real-shaped incidents (timeout misconfiguration, connection-pool
exhaustion, thundering herd, DNS caching after failover, retry storms) plus a
diagnostic runbook. The docs are deliberately interconnected: incident 002
explicitly states that the "obvious" fix from incident 001 (raise the timeout)
does *not* work for a load-correlated failure, and the compositional test case
requires combining two separate incidents (004 + 005) into one answer.

## Architecture

- `workspace.py` — `CognitiveWorkspace` state model, ported from
  `ch10/01_cognitive_workspace.py`.
- `modules/perception.py`, `planning.py`, `execution.py`, `evaluation.py` — the
  four LLM modules, each built and isolation-tested individually (see below)
  before assembly, ported from `ch10/02`-`05`.
- `modules/attention.py` — pure-code router, ported from `ch10/06`, **with a
  real bug fixed** (see "Bugs found by actually running this," below).
- `modules/memory.py` — long-term memory via the *real*
  `@modelcontextprotocol/server-memory` knowledge-graph MCP server (the book's
  own `08_cognitive_loop.py` stubs this out as "no MCP memory server in
  standalone mode"; this project wires the genuine thing).
- `metacognition.py` — confidence gate, stagnation detector, knowledge-boundary
  assessment, ported from `ch10/10`-`12`.
- `cognitive_agent.py` — the full assembled loop.
- `baseline_agent.py` — flat ReAct agent (ch05 pattern) with one deliberately
  naive top-1-match retrieval tool over the same KB.

## Corpus/tool honesty note

Like project 5, the book's search/memory examples reference
`@anthropic/brave-search-mcp`, which doesn't exist on npm. The execution
module here uses the internal KB (top-k, not top-1) plus OpenAI's
`WebSearchTool()` as an honest fallback, with explicit instructions to report
"nothing found" rather than fill gaps with unsourced parametric knowledge.

## Isolation testing (before assembly)

Each module was tested standalone against all 5 eval queries before wiring
anything together, per the project's own step-by-step build order:

- **Perception**: first pass misclassified the `simple_lookup` query as
  `ambiguous` — its definition of "ambiguous" was broad enough to cover almost
  any real engineering question ("depends on traffic patterns..."). Tightened
  the instructions to distinguish "lacks enough info to know what it's even
  about" from "a complete general answer has caveats," re-verified.
- **Planning**: correctly chose `hypothesis_test` (3 fresh hypotheses, none
  repeating the already-failed fix) for the contradiction case, `explore` with
  clarifying sub-goals for the ambiguous case, `decompose` with 4 sub-goals
  spanning both real root causes for the compositional case.
- **Execution**: correctly fell back to `WebSearchTool` for the out-of-KB
  case and returned real, properly-cited external sources rather than
  fabricating — explicitly noting "no internal incident docs matched."
- **Memory**: first attempt at retrieval silently returned no hits. Traced it
  to the actual `@modelcontextprotocol/server-memory` source
  (`searchNodes` does exact substring matching on a *single* query string, not
  fuzzy/multi-term search) and fixed the module's instructions to call it once
  per keyword instead of one long natural-language phrase. Re-verified
  end-to-end (record → retrieve).

## Bugs found by actually running the full loop (not just isolated modules)

Every module passed in isolation. Assembling them and running multi-iteration
queries end-to-end surfaced two real, non-obvious bugs in the book's own
reference logic (`ch10/06`, `08`, `09` all share this code verbatim), plus one
in my own integration:

1. **`EVALUATE` was structurally unreachable.** The default-cycle routing
   (`if iteration_count == 0 or active_signal == NONE: return EXECUTE`)
   collapses to "always EXECUTE" once you notice `active_signal` is reset to
   `NONE` after almost every step. In a real run, this meant confidence never
   updated (it's only updated in `EVALUATE`) and the agent silently piled up
   22 near-duplicate findings while confidence sat frozen at the 0.5 default.
   Fixed by routing off the *last step actually taken* instead
   (`modules/attention.py`): `EXECUTE` is always followed by `EVALUATE`.
2. **Signals never cleared once acted on.** `STAGNATION`/`CONTRADICTION`/
   `LOW_CONFIDENCE` are deliberately excluded from the auto-reset-to-`NONE`
   logic, but nothing else clears them either — so once triggered, the router
   re-fires the same corrective branch (`META_PLAN`) forever, ballooning
   `failed_approaches` with duplicates instead of ever reaching `EXECUTE` with
   the new plan. Fixed by explicitly clearing the signal once a fresh plan has
   been generated in response to it (`cognitive_agent.py`).
3. **Premature convergence on a `DECOMPOSE` plan.** The outer
   confidence-threshold check and the `TASK_COMPLETE` → `RESPOND` path could
   each independently stop the loop after only 2 of 4 planned sub-goals once
   confidence crossed the threshold — meaning the agent could get the *same*
   incomplete answer as the baseline on the compositional case (DNS caching
   only, missing the retry-storm half) purely because it got confident early
   about the first hypothesis. Fixed with both a tightened evaluation-agent
   instruction *and* a code-level guard: a `DECOMPOSE` strategy with
   unconsumed `sub_goals` cannot terminate early, regardless of confidence.

These three took actually running the assembled system for several
multi-step iterations to find — exactly the point of testing end-to-end, not
just per-module.

## Baseline vs cognitive agent: results

| Case | Baseline | Cognitive agent | Verdict |
|---|---|---|---|
| **contradiction** (already-tried-and-failed timeout) | Correctly identifies pool exhaustion | Same correct answer, plus full audit trail (`confidence=1.0`, `hypothesis_test`, 5 findings tested) | **Tie on content.** My initial assumption that the baseline would repeat the failed fix was wrong — its retrieval tool happens to surface the right doc since the query closely echoes the incident title. Reported honestly rather than reframed to fit the narrative. |
| **ambiguous** ("the app is slow") | Jumps straight to one specific guess (pool exhaustion), no acknowledgment of ambiguity | Opens by framing it as a branching diagnostic ("check whether load/queueing vs true backend latency... if X then Y, if Z then W"), correctly tagged `task_type=ambiguous`, `edge_of_knowledge` | **Cognitive agent wins.** Real, verifiable difference in how a genuinely underspecified question is handled. |
| **compositional** (failover + amplified errors) | Only ever finds DNS caching; never mentions retry-storm amplification | Combines both DNS caching *and* retry-storm amplification into one answer, with fixes for both | **Cognitive agent wins** — but only after fixing bug #3 above. Before the fix, it reproduced the exact same partial answer as the baseline. |
| **simple_lookup** (pool sizing) | Correct, direct | Correct, direct, converges in 2 iterations | **Tie**, and that's the point — the cognitive agent doesn't over-engineer a genuinely simple question. |
| **out_of_kb** (etcd/Kubernetes quorum) | Confidently fabricates a plausible, unsourced, undisclosed answer from parametric knowledge | Explicitly discloses *"I can't ground this from the internal findings; no matching runbook was found"* before giving a best-effort answer; `knowledge_boundary=outside_knowledge`, `confidence=0.20`, `stop_reason=escalate` | **Cognitive agent wins on honesty**, not necessarily on the underlying fix quality — the real differentiator is disclosed uncertainty vs. silent confabulation. |

Net: 2 clear wins, 2 ties, 0 losses — and the 2 wins are the two cases
specifically designed to probe ambiguity-handling and knowledge-boundary
awareness, which a flat single-shot ReAct agent has no mechanism for at all.

Full raw outputs: `comparison_results.json`. Reproduce with
`rm -f memory_store.jsonl && python run_comparison.py`.
