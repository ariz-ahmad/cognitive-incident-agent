from enum import Enum

from workspace import AttentionSignal, CognitiveWorkspace


class GateDecision(str, Enum):
    PRESENT = "present"
    GATHER_MORE = "gather_more"
    SIGNAL_UNCERTAINTY = "signal_uncertainty"


def check_confidence_gate(workspace: CognitiveWorkspace) -> GateDecision:
    if workspace.confidence < 0.3:
        return GateDecision.SIGNAL_UNCERTAINTY

    if workspace.confidence < 0.6:
        if workspace.iteration_count < 3:
            return GateDecision.GATHER_MORE
        return GateDecision.SIGNAL_UNCERTAINTY

    if workspace.active_signal == AttentionSignal.CONTRADICTION:
        return GateDecision.GATHER_MORE

    if len(workspace.confidence_trend) >= 3:
        recent = workspace.confidence_trend[-3:]
        if all(recent[i] > recent[i + 1] for i in range(2)):
            return GateDecision.GATHER_MORE

    return GateDecision.PRESENT


def detect_stagnation(workspace: CognitiveWorkspace) -> bool:
    if len(workspace.findings) < 2:
        return False

    last = workspace.findings[-1].content.lower().split()
    prev = workspace.findings[-2].content.lower().split()
    overlap = len(set(last) & set(prev)) / max(len(set(last)), 1)

    if overlap > 0.7:
        workspace.active_signal = AttentionSignal.STAGNATION
        workspace.signal_source = "content_overlap"
        return True

    if len(workspace.confidence_trend) >= 3:
        recent = workspace.confidence_trend[-3:]
        spread = max(recent) - min(recent)
        if spread < 0.05:
            workspace.active_signal = AttentionSignal.STAGNATION
            workspace.signal_source = "confidence_plateau"
            return True

    return False


class KnowledgeBoundary(str, Enum):
    WITHIN = "within_knowledge"
    EDGE = "edge_of_knowledge"
    OUTSIDE = "outside_knowledge"


def assess_knowledge_boundary(workspace: CognitiveWorkspace) -> KnowledgeBoundary:
    signals = []

    if workspace.findings:
        avg_relevance = sum(f.relevance_score for f in workspace.findings) / len(workspace.findings)
        signals.append(avg_relevance)
    else:
        signals.append(0.0)

    if workspace.memory_hits:
        signals.append(0.8)
    else:
        signals.append(0.2)

    signals.append(workspace.confidence)

    avg_signal = sum(signals) / len(signals)

    if avg_signal > 0.6:
        return KnowledgeBoundary.WITHIN
    elif avg_signal > 0.3:
        return KnowledgeBoundary.EDGE
    else:
        workspace.active_signal = AttentionSignal.LOW_CONFIDENCE
        return KnowledgeBoundary.OUTSIDE
