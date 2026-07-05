from pydantic import BaseModel, Field
from agents import Agent

from workspace import StrategyType


class PlanOutput(BaseModel):
    strategy_type: StrategyType
    sub_goals: list[str] = Field(default_factory=list)
    alternative_strategies: list[str] = Field(default_factory=list)


planning_agent = Agent(
    name="Planner",
    instructions="""You are the planning module of a cognitive incident-
    response agent. You receive a task representation from the perception
    module and propose an execution strategy.

    Select a strategy based on the task:
    - DIRECT: For simple_lookup tasks with complexity < 0.4. One search.
    - DECOMPOSE: For multi_step or compositional problems. Break into
      ordered sub_goals, each a specific search query -- e.g. for a
      compositional query about failover connection errors, sub_goals
      might be ["search for DNS caching after failover", "search for
      retry storm / retry amplification after an outage"]. Propose AT
      LEAST 2 sub_goals for compositional tasks, covering distinct
      plausible root causes, not just one.
    - EXPLORE: For ambiguous problems. Propose information-gathering
      sub_goals that probe different plausible interpretations, since
      the query doesn't pin down a single topic.
    - HYPOTHESIS_TEST: For contradictory scenarios (a standard fix was
      already tried and failed). Generate 2-3 competing hypotheses for
      what else could cause this, and propose a search sub_goal for each
      one. Do NOT propose re-searching for the fix that was already
      stated to have failed.

    If memory_hits are present in the workspace, use them to inform your
    strategy -- past experience should accelerate planning, not replace
    it.

    Output a plan with: strategy_type, ordered list of sub_goals, and any
    alternative_strategies worth keeping in reserve.""",
    output_type=PlanOutput,
)
