from workspace import AttentionSignal, CognitiveWorkspace, StrategyType


def route_attention(workspace: CognitiveWorkspace) -> str:
    """Read workspace signals and determine next module. Pure code, no LLM
    call -- this is what makes attention routing fast and deterministic."""

    # System 1 fast path: bypass full cognitive cycle for simple, familiar
    # problems (requires memory to have already seen something similar).
    if (
        workspace.complexity_estimate < 0.3
        and workspace.memory_hits
        and workspace.active_signal == AttentionSignal.NONE
    ):
        return "FAST_RESPOND"

    if workspace.active_signal == AttentionSignal.TASK_COMPLETE:
        return "RESPOND"

    if workspace.active_signal == AttentionSignal.STAGNATION:
        workspace.failed_approaches.append(workspace.current_strategy.value)
        return "META_PLAN"

    if workspace.active_signal == AttentionSignal.CONTRADICTION:
        workspace.current_strategy = StrategyType.HYPOTHESIS_TEST
        return "PLAN"

    if workspace.active_signal == AttentionSignal.LOW_CONFIDENCE:
        if workspace.confidence < 0.2:
            return "ESCALATE"
        return "PLAN"

    if workspace.active_signal == AttentionSignal.KNOWLEDGE_GAP:
        return "MEMORY"

    # Default cognitive cycle. Routed off the LAST step actually taken,
    # not iteration_count/active_signal -- those are almost always 0/NONE
    # by the time this runs (the signal is cleared right after being
    # acted on), which made EVALUATE structurally unreachable in an
    # earlier version of this router: it always fell through to EXECUTE
    # instead, so confidence never updated and stagnation/contradiction
    # were never actually caught.
    last_step = workspace.steps_taken[-1] if workspace.steps_taken else None

    if not workspace.extracted_entities:
        return "PERCEIVE"
    if last_step == "EXECUTE":
        return "EVALUATE"
    if not workspace.sub_goals:
        return "PLAN"
    return "EXECUTE"
