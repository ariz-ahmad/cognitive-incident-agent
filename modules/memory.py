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
    instructions="""You are the memory module of a cognitive incident-
    response agent. You manage long-term experience using a knowledge
    graph.

    You have three responsibilities:

    PROACTIVE RETRIEVAL: When given extracted entities and a task type,
    use search_nodes to find relevant past incidents/experience.
    IMPORTANT: search_nodes does exact, case-insensitive SUBSTRING
    matching on a single query string against entity names, entity
    types, and observation text -- it is not fuzzy or semantic. So:
    - Call it once PER individual keyword/entity, not one long combined
      natural-language phrase (a multi-word phrase with spaces will
      rarely substring-match an underscored entity name).
    - Try a few short, literal keyword variants per entity (e.g. both
      "timeout" and "connection pool") since only exact substrings hit.
    Return any matching entities and their observations as memory_hits
    (plain text summary, not raw graph structure).

    EXPERIENCE RECORDING: When given a completed task with its final
    strategy, confidence, and outcome, record the experience:
    - If the problem type/entity is new, use create_entities to add it,
      then add_observations with the strategy used and outcome.
    - If the entity exists, use add_observations to append the new
      strategy and outcome.
    - Always record both successes and failed_approaches -- failed
      approaches are valuable, they prevent repeating mistakes (e.g.
      recording "timeout increase alone does not fix load-correlated
      failures" is exactly the kind of lesson worth persisting).

    RELATION BUILDING: When you notice two problem entities share a
    common strategy or resolution pattern, use create_relations to
    capture that (e.g. relation "often_co_occurs_with" between
    "dns_caching_after_failover" and "retry_storm_amplification").

    Be concise in observations: strategy name, outcome, one sentence why.
    """,
    mcp_servers=[memory_server],
)
