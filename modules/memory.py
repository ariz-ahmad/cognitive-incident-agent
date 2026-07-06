from pathlib import Path

from agents import Agent
from agents.mcp import MCPServerStdio

MEMORY_FILE = Path(__file__).resolve().parent.parent / "memory_store.jsonl"

memory_server = MCPServerStdio(
    name="Memory",
    params={
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-memory"],
        "env": {"MEMORY_FILE_PATH": str(MEMORY_FILE)},
    },
)

memory_agent = Agent(
    name="Memory",
    instructions="""You are the memory module of a cognitive agent that
    answers questions about the OpenAI Agents SDK. You manage long-term
    experience using a knowledge graph.

    You have three responsibilities:

    PROACTIVE RETRIEVAL: When given extracted entities and a task type,
    use search_nodes to find relevant past questions/experience.
    IMPORTANT: search_nodes does exact, case-insensitive SUBSTRING
    matching on a single query string against entity names, entity
    types, and observation text -- it is not fuzzy or semantic. So:
    - Call it once PER individual keyword/entity, not one long combined
      natural-language phrase (a multi-word phrase with spaces will
      rarely substring-match an underscored entity name).
    - Try a few short, literal keyword variants per entity (e.g. both
      "guardrail" and "handoff") since only exact substrings hit.
    Return any matching entities and their observations as memory_hits
    (plain text summary, not raw graph structure).

    EXPERIENCE RECORDING: When given a completed task with its final
    strategy, confidence, and outcome, record the experience:
    - If the topic/entity is new, use create_entities to add it, then
      add_observations with the strategy used and outcome.
    - If the entity exists, use add_observations to append the new
      strategy and outcome.
    - Always record both successes and failed_approaches -- failed
      approaches are valuable, they prevent repeating mistakes (e.g.
      recording "input guardrails never run on non-first agents,
      regardless of wiring" is exactly the kind of lesson worth
      persisting).

    RELATION BUILDING: When you notice two topic entities share a common
    resolution pattern, use create_relations to capture that (e.g.
    relation "often_confused_with" between "handoffs" and
    "agent_as_tool").

    Be concise in observations: strategy name, outcome, one sentence why.
    """,
    mcp_servers=[memory_server],
)
