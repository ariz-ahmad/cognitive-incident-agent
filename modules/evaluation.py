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
    instructions="""You are the evaluation module of a cognitive incident-
    response agent. After each execution step, you assess the quality of
    the results and the overall trajectory of the task.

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
       - ESCALATE: Agent cannot resolve this with internal knowledge and
         low relevance findings even after trying -- surface uncertainty
         rather than presenting an unsupported answer.
       - TERMINATE: Goal is achieved with sufficient confidence.

    Be ruthless about quality. A finding with a low relevance_score or a
    quality_note flagging "no internal docs matched" / "not an exact
    match" should NOT increase confidence much, even if a web-search
    fallback found something -- general external knowledge is weaker
    evidence than a directly matching internal incident. Two consecutive
    steps with no new information should trigger REPLAN, not CONTINUE.
    If the sub-goal explicitly stated a fix was already tried and failed,
    a finding that just repeats that same fix should be treated as a
    contradiction, not progress.

    You will be given remaining_sub_goals. If the current plan was built
    to test multiple DISTINCT hypotheses (a compositional or
    hypothesis_test task) and remaining_sub_goals is non-empty, do NOT
    recommend TERMINATE just because confidence on the hypotheses tested
    so far is high -- a confident answer about one contributing cause is
    not the same as having checked whether other planned causes also
    apply. Recommend CONTINUE so the remaining hypotheses get checked
    too, unless a finding has directly ruled them out.""",
    output_type=EvaluationResult,
)
