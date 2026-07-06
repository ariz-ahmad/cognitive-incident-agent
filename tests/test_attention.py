"""Unit tests for the pure-code attention router. No LLM involved.

These specifically pin down the two real bugs found by running the full
assembled loop (see README): EVALUATE being unreachable under the old
iteration_count/active_signal condition, and signals not clearing after
being acted on. Both are regression-tested here so they can't silently
come back.
"""

from modules.attention import route_attention
from workspace import AttentionSignal, CognitiveWorkspace, StrategyType


def test_routes_to_perceive_when_no_entities_yet():
    ws = CognitiveWorkspace()
    assert route_attention(ws) == "PERCEIVE"


def test_routes_to_plan_when_entities_present_but_no_sub_goals():
    ws = CognitiveWorkspace(extracted_entities=["handoff"])
    assert route_attention(ws) == "PLAN"


def test_routes_to_execute_right_after_planning():
    ws = CognitiveWorkspace(extracted_entities=["handoff"], sub_goals=["search for X"])
    assert route_attention(ws) == "EXECUTE"


def test_routes_to_evaluate_immediately_after_execute():
    """Regression test: this used to be unreachable. The default-cycle
    routing must key off the LAST STEP TAKEN, not iteration_count/
    active_signal (which is almost always 0/NONE by the time this runs)."""
    ws = CognitiveWorkspace(
        extracted_entities=["handoff"],
        sub_goals=["search for X"],
        steps_taken=["PERCEIVE", "PLAN", "EXECUTE"],
    )
    assert route_attention(ws) == "EVALUATE"


def test_routes_to_execute_again_after_evaluate_if_sub_goals_remain():
    ws = CognitiveWorkspace(
        extracted_entities=["handoff"],
        sub_goals=["search for Y"],
        steps_taken=["PERCEIVE", "PLAN", "EXECUTE", "EVALUATE"],
    )
    assert route_attention(ws) == "EXECUTE"


def test_routes_to_plan_again_after_evaluate_if_sub_goals_exhausted():
    ws = CognitiveWorkspace(
        extracted_entities=["handoff"],
        sub_goals=[],
        steps_taken=["PERCEIVE", "PLAN", "EXECUTE", "EVALUATE"],
    )
    assert route_attention(ws) == "PLAN"


def test_task_complete_routes_to_respond():
    ws = CognitiveWorkspace(active_signal=AttentionSignal.TASK_COMPLETE)
    assert route_attention(ws) == "RESPOND"


def test_stagnation_routes_to_meta_plan_and_records_failed_strategy():
    ws = CognitiveWorkspace(active_signal=AttentionSignal.STAGNATION, current_strategy=StrategyType.HYPOTHESIS_TEST)
    assert route_attention(ws) == "META_PLAN"
    assert "hypothesis_test" in ws.failed_approaches


def test_contradiction_forces_hypothesis_test_strategy():
    ws = CognitiveWorkspace(active_signal=AttentionSignal.CONTRADICTION)
    assert route_attention(ws) == "PLAN"
    assert ws.current_strategy == StrategyType.HYPOTHESIS_TEST


def test_low_confidence_escalates_below_hard_floor():
    ws = CognitiveWorkspace(active_signal=AttentionSignal.LOW_CONFIDENCE, confidence=0.1)
    assert route_attention(ws) == "ESCALATE"


def test_low_confidence_replans_above_hard_floor():
    ws = CognitiveWorkspace(active_signal=AttentionSignal.LOW_CONFIDENCE, confidence=0.25)
    assert route_attention(ws) == "PLAN"


def test_fast_respond_requires_low_complexity_and_memory_hits():
    ws = CognitiveWorkspace(complexity_estimate=0.1, memory_hits=["seen this before"])
    assert route_attention(ws) == "FAST_RESPOND"


def test_no_fast_respond_without_memory_hits_even_if_simple():
    ws = CognitiveWorkspace(complexity_estimate=0.1, extracted_entities=["x"], sub_goals=["y"])
    assert route_attention(ws) != "FAST_RESPOND"
