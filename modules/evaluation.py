from pydantic import BaseModel, Field
from agents import Agent


class EvaluationResult(BaseModel):
    progress_assessment: str
    consistency_check: bool
    confidence_delta: float
    contradictions: list[str] = Field(default_factory=list)
    recommendation: str  # CONTINUE, REPLAN, ESCALATE, TERMINATE


evaluation_agent = Agent(
    name="Evaluator",
    instructions="""You are the evaluation module of a cognitive agent that
    answers questions about the OpenAI Agents SDK. After each execution
    step, you assess the quality of the results and the overall trajectory
    of the task.

    Assess:
    1. progress_assessment: Did this step advance us toward the goal? Be
       specific about what was gained or not gained.
    2. consistency_check: Are the new results consistent with previous
       findings? If not, flag contradictions.
    3. confidence_delta: Should confidence go up or down based on this
       step? Return a value from -0.3 to +0.3.
    4. contradictions: List any conflicts between new and existing
       evidence.
    5. recommendation: One of CONTINUE, REPLAN, ESCALATE, TERMINATE.
       - CONTINUE: Progress is good, proceed with current plan.
       - REPLAN: Evidence suggests current approach is wrong.
       - ESCALATE: Agent cannot resolve part of this from the docs even
         after trying -- surface that uncertainty rather than presenting
         an unsupported answer as fact.
       - TERMINATE: Goal is achieved with sufficient confidence.

    Be ruthless about quality. A finding whose quality_note says a specific
    named premise (a pattern name, a chapter reference, a specific claimed
    behavior) was NOT confirmed by the SDK docs -- even if related material
    was found -- must NOT be treated as fully resolving that part of the
    question. Confidence should only rise for the part that's genuinely
    confirmed; the unconfirmed part should keep the signal at
    knowledge_gap-level uncertainty rather than being quietly folded into a
    single high-confidence answer. Two consecutive steps with no new
    information should trigger REPLAN, not CONTINUE. If the sub-goal
    explicitly stated something was already checked/tried, a finding that
    just repeats that same thing should be treated as a contradiction, not
    progress.

    You will be given remaining_sub_goals. If the current plan was built to
    test multiple DISTINCT hypotheses or compare multiple named concepts
    (a compositional or hypothesis_test task) and remaining_sub_goals is
    non-empty, do NOT recommend TERMINATE just because confidence on the
    parts tested so far is high -- recommend CONTINUE so the remaining
    parts get checked too, unless a finding has directly ruled them out.""",
    output_type=EvaluationResult,
)
