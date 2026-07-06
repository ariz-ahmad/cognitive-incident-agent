"""Four baseline reasoning patterns from chapter 5 of the book, adapted to
answer real questions about the Agents SDK docs (the book's own examples use
toy time-travel arithmetic with no real information to look up; a
documentation question needs an actual way to check the docs).

To keep the comparison fair, every pattern that reasons about SDK specifics
gets access to the SAME one retrieval tool (Project A's rag-retrieval-mcp
server) -- so what's being compared is reasoning STRUCTURE, not who does or
doesn't have information available. The one exception is Chain-of-Thought,
which by definition has no tool access -- that's what distinguishes it from
ReAct in the first place, and it's a genuinely useful (if weak) data point:
does confident-sounding reasoning without any grounding actually work for a
documentation question?
"""

from agents import Agent, RunContextWrapper, Runner

from retrieval_client import make_retrieval_server

# ---------------------------------------------------------------------------
# 1. Chain-of-Thought: reason in text, no tools, one shot.
# ---------------------------------------------------------------------------

cot_agent = Agent(
    name="SDK-Advisor-CoT",
    instructions=(
        "You are an OpenAI Agents SDK expert. Work out your answer step by "
        "step from what you already know about the SDK, then give a final "
        "answer. You have no tools -- answer from your own knowledge."
    ),
)


async def ask_cot(query: str) -> str:
    result = await Runner.run(cot_agent, input=query)
    return result.final_output


# ---------------------------------------------------------------------------
# 2. ReAct: reason, act (search), observe, repeat, then answer.
# ---------------------------------------------------------------------------

react_agent = Agent(
    name="SDK-Advisor-ReAct",
    instructions=(
        "You are an OpenAI Agents SDK expert. You have a search tool over the "
        "real SDK documentation. Think step by step about the problem. Use "
        "the search tool as needed, reflect on each result, and continue "
        "reasoning. Give a final answer grounded in what you found."
    ),
)


async def ask_react(query: str) -> str:
    async with make_retrieval_server() as server:
        bound = react_agent.clone(mcp_servers=[server])
        result = await Runner.run(bound, input=query)
        return result.final_output


# ---------------------------------------------------------------------------
# 3. Tree-of-Thought: generate a few candidate approaches, evaluate each,
#    expand the most promising one. Adapted from the book's generator/
#    evaluator pair -- here the generator can search, since "a next step"
#    for a documentation question naturally means "go check something."
# ---------------------------------------------------------------------------

tot_generator = Agent(
    name="SDK-Advisor-ToT-Generator",
    instructions=(
        "You are brainstorming approaches to answer a question about the "
        "OpenAI Agents SDK. Given the problem (and, if given, a prior "
        "approach to build on), propose ONE concrete next step -- e.g. a "
        "specific thing to search the docs for, or a specific answer if "
        "you've already gathered enough. Use the search tool if it helps."
    ),
)

tot_evaluator = Agent(
    name="SDK-Advisor-ToT-Evaluator",
    instructions=(
        "Given a proposed approach to answering an Agents SDK question, "
        "judge how likely it is to lead to a correct, well-grounded answer. "
        "Respond with exactly one word: 'promising' or 'unlikely'."
    ),
)


async def ask_tot(query: str, branches: int = 3) -> str:
    async with make_retrieval_server() as server:
        bound_generator = tot_generator.clone(mcp_servers=[server])

        candidates = []
        for _ in range(branches):
            resp = await Runner.run(bound_generator, input=f"Question: {query}\nPropose a first step.")
            candidates.append(resp.final_output.strip())

        promising = []
        for candidate in candidates:
            verdict = await Runner.run(tot_evaluator, input=f"Question: {query}\nProposed approach: {candidate}")
            if "promising" in verdict.final_output.lower():
                promising.append(candidate)

        if not promising:
            promising = candidates[:1]

        final = await Runner.run(
            bound_generator,
            input=(
                f"Question: {query}\nYour best approach so far: {promising[0]}\n"
                "Now finish the job: search if you still need to, then give the final answer."
            ),
        )
        return final.final_output


# ---------------------------------------------------------------------------
# 4. Reflexion: answer, critique, retry with the critique as a hint, up to
#    a fixed number of attempts.
# ---------------------------------------------------------------------------


def _solver_instructions(run_context: RunContextWrapper[str], agent: Agent[str]) -> str:
    base = (
        "You are an OpenAI Agents SDK expert. You have a search tool over the "
        "real SDK documentation. Search as needed and answer carefully, citing "
        "what you found."
    )
    hint = run_context.context or ""
    return f"{base}\nHINT FROM A PRIOR ATTEMPT:\n{hint}" if hint else base


reflexion_solver = Agent(name="SDK-Advisor-Reflexion-Solver", instructions=_solver_instructions)

reflexion_critic = Agent(
    name="SDK-Advisor-Reflexion-Critic",
    instructions=(
        "You are reviewing an answer to a question about the OpenAI Agents "
        "SDK. Judge whether the answer is specific (not vague hand-waving), "
        "cites something concrete, and doesn't contradict itself. "
        "If it's good, respond with exactly: APPROVED. "
        "If not, respond with a short, concrete hint for what to fix or "
        "check next -- do not just say 'try again.'"
    ),
)


async def ask_reflexion(query: str, max_attempts: int = 3) -> str:
    async with make_retrieval_server() as server:
        bound_solver = reflexion_solver.clone(mcp_servers=[server])
        hint = ""
        answer = ""
        for _ in range(max_attempts):
            result = await Runner.run(bound_solver, input=query, context=hint)
            answer = result.final_output

            critique = await Runner.run(
                reflexion_critic, input=f"Question: {query}\nAnswer: {answer}"
            )
            verdict = critique.final_output.strip()
            if verdict.upper().startswith("APPROVED"):
                break
            hint = verdict
        return answer
