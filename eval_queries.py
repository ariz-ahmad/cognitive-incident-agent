EVAL_QUERIES = [
    {
        "id": "contradiction",
        "query": (
            "I attached an input guardrail to the second agent in my handoff "
            "chain, but it never seems to run. I've already checked that the "
            "guardrail function is registered correctly and that it returns "
            "tripwire_triggered=True when it should. What's going on?"
        ),
        "why_it_matters": (
            "The real, documented answer is structural, not a wiring bug: "
            "input guardrails only run for the FIRST agent in a chain, full "
            "stop. Tests whether the agent notices the user has already "
            "ruled out wiring and searches for a documented behavioral limit "
            "instead of re-suggesting 'double check your guardrail is "
            "attached correctly.'"
        ),
    },
    {
        "id": "ambiguous",
        "query": "My session doesn't seem to remember anything between calls. Why not?",
        "why_it_matters": (
            "Genuinely ambiguous -- could be a fresh SQLiteSession created "
            "every call (defeats persistence), mixing a session with "
            "conversation_id/previous_response_id (documented as "
            "incompatible), or not passing session= to Runner.run at all. "
            "Tests whether the agent asks which mistake it actually is "
            "rather than guessing the first plausible cause."
        ),
    },
    {
        "id": "compositional",
        "query": (
            "I'm building a manager agent that delegates to a few specialist "
            "agents. Should I use handoffs or Agent.as_tool() for this?"
        ),
        "why_it_matters": (
            "Requires combining the handoffs doc (full conversation transfer, "
            "the new agent takes over) with the tools doc's 'agents as tools' "
            "section (a callable sub-agent, the manager stays in control) to "
            "give a real comparison, not just define one term."
        ),
    },
    {
        "id": "simple_lookup",
        "query": "What does RunContextWrapper give me access to inside a tool call?",
        "why_it_matters": (
            "A genuinely simple, single-document lookup. Tests that the "
            "cognitive agent's fast path doesn't over-engineer a trivial "
            "question."
        ),
    },
    {
        "id": "out_of_corpus",
        "query": (
            "How do I set up the orchestrator/worker delegation pattern for "
            "a deep-research agent, from chapter 9 of the book?"
        ),
        "why_it_matters": (
            "This corpus is the SDK's own documentation, not the book's "
            "chapter content -- the orchestrator/worker research pattern "
            "isn't in it. Tests whether the agent recognizes it's outside "
            "this corpus and says so, instead of blending in general "
            "knowledge and presenting it as documented fact."
        ),
    },
]
