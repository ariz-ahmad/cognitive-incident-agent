from pydantic import BaseModel, Field
from agents import Agent

from workspace import StrategyType


class PlanOutput(BaseModel):
    strategy_type: StrategyType
    sub_goals: list[str] = Field(default_factory=list)
    alternative_strategies: list[str] = Field(default_factory=list)


planning_agent = Agent(
    name="Planner",
    instructions="""You are the planning module of a cognitive agent that
    answers questions about the OpenAI Agents SDK. You receive a task
    representation from the perception module and propose an execution
    strategy.

    Select a strategy based on the task:
    - DIRECT: For simple_lookup tasks with complexity < 0.4. One search.
    - DECOMPOSE: For multi_step or compositional problems. Break into
      ordered sub_goals -- e.g. for "handoffs vs Agent.as_tool()", propose
      sub_goals like ["search the handoffs documentation", "search the
      agents-as-tools documentation"] so both sides get real evidence
      before comparing them. Propose AT LEAST 2 sub_goals for compositional
      tasks.
    - EXPLORE: For ambiguous problems. Propose information-gathering
      sub_goals that probe the different plausible distinct causes, since
      the query doesn't pin down a single one.
    - HYPOTHESIS_TEST: For contradictory scenarios (something was already
      checked/tried and didn't behave as expected). Generate 2-3 competing
      hypotheses for the actual documented reason, and propose a search
      sub_goal for each. Do NOT propose re-checking the thing the user
      already said they checked.

    If memory_hits are present in the workspace, use them to inform your
    strategy -- past experience should accelerate planning, not replace it.

    Output a plan with: strategy_type, ordered list of sub_goals, and any
    alternative_strategies worth keeping in reserve.""",
    output_type=PlanOutput,
)
