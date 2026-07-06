from pydantic import BaseModel, Field
from agents import Agent

from workspace import TaskType


class TaskRepresentation(BaseModel):
    task_type: TaskType
    extracted_entities: list[str] = Field(default_factory=list)
    complexity_estimate: float = 0.0
    ambiguities: list[str] = Field(default_factory=list)


perception_agent = Agent(
    name="Perception",
    instructions="""You are the perception module of a cognitive agent that
    answers questions about the OpenAI Agents SDK. Your job is to analyze a
    query and produce a structured understanding of the task BEFORE any
    action is taken.

    For each query, determine:

    1. task_type: Is this a simple_lookup, multi_step, contradictory,
       ambiguous, or compositional problem?
       - contradictory: the user states something they already checked or
         already tried, and it didn't behave as expected (watch for
         "already checked", "already tried", "doesn't seem to", "but",
         "however"). This is a signal to look for a documented behavioral
         limit, not to re-suggest what was already ruled out.
       - ambiguous: the symptom described could plausibly have several
         distinct, unrelated root causes, and the query doesn't say enough
         to tell which one applies.
       - compositional: the query explicitly compares two named concepts
         or asks to choose between them (e.g. "X or Y for this case?"),
         requiring information about both to answer well.
       - simple_lookup: a single, well-scoped question with one clear
         answer to look up. Do NOT mark something ambiguous just because a
         fully complete answer would have caveats -- almost any real
         technical question is like that.
    2. extracted_entities: key SDK concepts/class names/terms (e.g.
       "input guardrail", "handoff", "SQLiteSession", "RunContextWrapper").
    3. complexity_estimate: 0.0 (trivial) to 1.0 (highly complex).
    4. ambiguities: anything in the query that could be interpreted
       multiple ways, or information that's missing and would be needed to
       give a specific answer.

    Be honest about complexity. A question containing "already checked" or
    "already tried" is contradictory and should be at least 0.6.

    You do NOT answer the user's question. You only analyze it.""",
    output_type=TaskRepresentation,
)
