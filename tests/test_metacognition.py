"""Unit tests for the three pure-code metacognitive checks. No LLM involved
-- these are plain functions over the CognitiveWorkspace model, so they run
in CI on every push for free.
"""

from metacognition import (
    GateDecision,
    KnowledgeBoundary,
    assess_knowledge_boundary,
    check_confidence_gate,
    detect_stagnation,
)
from workspace import AttentionSignal, CognitiveWorkspace, Finding


# --- confidence gate ---


def test_confidence_gate_signals_uncertainty_below_hard_threshold():
    ws = CognitiveWorkspace(confidence=0.2)
    assert check_confidence_gate(ws) == GateDecision.SIGNAL_UNCERTAINTY


def test_confidence_gate_gathers_more_when_borderline_with_budget():
    ws = CognitiveWorkspace(confidence=0.45, iteration_count=1)
    assert check_confidence_gate(ws) == GateDecision.GATHER_MORE


def test_confidence_gate_signals_uncertainty_when_borderline_and_out_of_budget():
    ws = CognitiveWorkspace(confidence=0.45, iteration_count=5)
    assert check_confidence_gate(ws) == GateDecision.SIGNAL_UNCERTAINTY


def test_confidence_gate_presents_on_high_confidence():
    ws = CognitiveWorkspace(confidence=0.85, confidence_trend=[0.5, 0.65, 0.75, 0.85])
    assert check_confidence_gate(ws) == GateDecision.PRESENT


def test_confidence_gate_gathers_more_on_declining_trend_even_if_high():
    ws = CognitiveWorkspace(confidence=0.65, confidence_trend=[0.8, 0.75, 0.7, 0.65])
    assert check_confidence_gate(ws) == GateDecision.GATHER_MORE


def test_confidence_gate_gathers_more_on_unresolved_contradiction():
    ws = CognitiveWorkspace(confidence=0.9, active_signal=AttentionSignal.CONTRADICTION)
    assert check_confidence_gate(ws) == GateDecision.GATHER_MORE


# --- stagnation detection ---


def test_stagnation_detects_near_duplicate_findings():
    ws = CognitiveWorkspace(
        findings=[
            Finding(content="Input guardrails run only for the first agent", source="a"),
            Finding(content="Input guardrails only run for the first agent", source="b"),
        ]
    )
    assert detect_stagnation(ws) is True
    assert ws.active_signal == AttentionSignal.STAGNATION
    assert ws.signal_source == "content_overlap"


def test_stagnation_detects_confidence_plateau():
    ws = CognitiveWorkspace(
        confidence_trend=[0.55, 0.56, 0.55, 0.56],
        findings=[
            Finding(content="First distinct finding", source="a"),
            Finding(content="Second distinct finding", source="b"),
        ],
    )
    assert detect_stagnation(ws) is True
    assert ws.signal_source == "confidence_plateau"


def test_no_stagnation_with_distinct_progressing_findings():
    ws = CognitiveWorkspace(
        confidence_trend=[0.5, 0.6, 0.75],
        findings=[
            Finding(content="Handoffs transfer the full conversation", source="a"),
            Finding(content="Agent.as_tool keeps the manager in control", source="b"),
        ],
    )
    assert detect_stagnation(ws) is False


def test_no_stagnation_with_fewer_than_two_findings():
    ws = CognitiveWorkspace(findings=[Finding(content="Only one finding", source="a")])
    assert detect_stagnation(ws) is False


# --- knowledge boundary ---


def test_knowledge_boundary_within_with_strong_evidence():
    ws = CognitiveWorkspace(
        confidence=0.8,
        findings=[Finding(content="...", source="docs", relevance_score=0.9)],
        memory_hits=["past similar question"],
    )
    assert assess_knowledge_boundary(ws) == KnowledgeBoundary.WITHIN


def test_knowledge_boundary_outside_with_no_evidence():
    ws = CognitiveWorkspace(confidence=0.2)
    assert assess_knowledge_boundary(ws) == KnowledgeBoundary.OUTSIDE
    assert ws.active_signal == AttentionSignal.LOW_CONFIDENCE


def test_knowledge_boundary_edge_with_partial_evidence():
    ws = CognitiveWorkspace(
        confidence=0.4,
        findings=[Finding(content="...", source="blog", relevance_score=0.5)],
    )
    assert assess_knowledge_boundary(ws) == KnowledgeBoundary.EDGE
