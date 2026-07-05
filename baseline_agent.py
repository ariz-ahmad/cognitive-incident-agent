from pathlib import Path

from agents import Agent, Runner, function_tool
from dotenv import load_dotenv

load_dotenv()

KB_DIR = Path(__file__).with_name("kb")
_docs = {p.name: p.read_text() for p in sorted(KB_DIR.glob("*.md"))}


@function_tool
def search_incident_kb(query: str) -> str:
    """Search the incident knowledge base and return the single best-matching
    document (naive keyword-frequency scoring, top match only)."""
    query_lower = query.lower()
    query_words = [w.strip(".,?") for w in query_lower.split() if len(w.strip(".,?")) > 2]

    best_name, best_score = None, 0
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
        if score > best_score:
            best_name, best_score = name, score

    if best_name is None:
        return "No matching document found."
    return f"[{best_name}]\n{_docs[best_name]}"


baseline_agent = Agent(
    name="Incident ReAct Baseline",
    instructions=(
        "You are an incident-response assistant. You have one tool, "
        "search_incident_kb. First, think step-by-step about the problem. "
        "Use the tool to search the knowledge base. After using the tool, "
        "reflect on the result and provide the final answer with a "
        "recommended fix."
    ),
    tools=[search_incident_kb],
)


async def ask_baseline(query: str) -> str:
    result = await Runner.run(baseline_agent, input=query)
    return result.final_output
