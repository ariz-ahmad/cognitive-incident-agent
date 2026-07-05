from pathlib import Path

from agents import Agent, WebSearchTool, function_tool

from workspace import Finding

KB_DIR = Path(__file__).resolve().parent.parent / "kb"
_docs = {p.name: p.read_text() for p in sorted(KB_DIR.glob("*.md"))}


@function_tool
def search_incident_kb(query: str, top_k: int = 3) -> str:
    """Search the internal incident/runbook knowledge base. Returns the
    top_k best-matching documents (unlike a quick single-best-match tool,
    this returns multiple documents so compositional questions spanning
    more than one incident can be answered)."""
    query_lower = query.lower()
    query_words = [w.strip(".,?") for w in query_lower.split() if len(w.strip(".,?")) > 2]

    scored = []
    for name, text in _docs.items():
        text_lower = text.lower()
        score = 0
        if query_lower in text_lower:
            score += 10
        for w in query_words:
            score += text_lower.count(w) * 2
        found = sum(1 for w in query_words if w in text_lower)
        if len(query_words) > 1 and found > 1:
            score += found
        if score > 0:
            scored.append((score, name))

    if not scored:
        return "No matching internal documents found."

    scored.sort(key=lambda x: x[0], reverse=True)
    parts = [f"[{name}] (match score {score})\n{_docs[name]}" for score, name in scored[:top_k]]
    return "\n\n---\n\n".join(parts)


execution_agent = Agent(
    name="Executor",
    instructions="""You are the execution module of a cognitive incident-
    response agent. You receive a specific sub-goal from the current plan
    and execute it using available tools.

    You have two tools:
    1. search_incident_kb - the internal incident/runbook knowledge base.
       ALWAYS try this first; it is authoritative for this organization's
       own incidents.
    2. Web search - use ONLY if search_incident_kb returns nothing
       relevant to the sub-goal, as a fallback for general knowledge not
       captured internally.

    For each result, provide:
    - content: The relevant information you found
    - source: Where it came from (the internal doc filename, or the web
      URL)
    - relevance_score: 0.0 to 1.0, how relevant to the sub-goal
    - quality_note: Any concerns about the result quality

    CRITICAL: Only report a Finding grounded in what a tool actually
    returned. If search_incident_kb returns "No matching internal
    documents found" and web search also turns up nothing genuinely
    relevant, you MUST still return a Finding, but with content stating
    plainly that no relevant information was found, relevance_score at or
    near 0.0, and a quality_note saying so explicitly. Do NOT fill the gap
    with your own general/parametric knowledge and present it as a
    grounded finding -- an honest "nothing found" is far more valuable
    than a plausible-sounding guess.""",
    tools=[search_incident_kb, WebSearchTool()],
    output_type=Finding,
)
