import json

from agents import Agent, Runner
from dotenv import load_dotenv
from pydantic import BaseModel

from metacognition import (
    GateDecision,
    KnowledgeBoundary,
    assess_knowledge_boundary,
    check_confidence_gate,
    detect_stagnation,
)
from modules.attention import route_attention
from modules.evaluation import evaluation_agent
from modules.execution import execution_agent
from modules.memory import memory_agent, memory_server
from modules.perception import perception_agent
from modules.planning import planning_agent
from retrieval_client import make_retrieval_server
from workspace import AttentionSignal, CognitiveWorkspace, StrategyType

load_dotenv()


# --- Workspace update helpers ---


def update_workspace_perception(workspace, result):
    output = result.final_output
    workspace.task_type = output.task_type
    workspace.extracted_entities = output.extracted_entities
    workspace.complexity_estimate = output.complexity_estimate
    workspace.ambiguities = output.ambiguities
    workspace.steps_taken.append("PERCEIVE")
    print(
        f"  [Perception] type={output.task_type.value} "
        f"complexity={output.complexity_estimate:.2f} entities={output.extracted_entities}"
    )


def update_workspace_memory(workspace, result):
    output = result.final_output
    if isinstance(output, str) and output.strip():
        workspace.memory_hits.append(output)
    workspace.steps_taken.append("MEMORY")
    print(f"  [Memory] hits={len(workspace.memory_hits)}")


def update_workspace_plan(workspace, result):
    output = result.final_output
    workspace.current_strategy = output.strategy_type
    workspace.sub_goals = output.sub_goals
    workspace.alternative_strategies = output.alternative_strategies
    workspace.steps_taken.append("PLAN")
    print(f"  [Planning] strategy={output.strategy_type.value} sub_goals={len(output.sub_goals)}")


def update_workspace_execution(workspace, result):
    output = result.final_output
    workspace.findings.append(output)
    if workspace.sub_goals:
        completed = workspace.sub_goals.pop(0)
        print(f"  [Execution] completed sub-goal: {completed[:70]}")
    print(f"  [Execution] found (relevance={output.relevance_score:.2f}): {output.content[:100]}")
    workspace.steps_taken.append("EXECUTE")
    detect_stagnation(workspace)


def update_workspace_evaluation(workspace, result):
    output = result.final_output
    workspace.confidence = max(0.0, min(1.0, workspace.confidence + output.confidence_delta))
    workspace.confidence_trend.append(workspace.confidence)

    if not output.consistency_check:
        workspace.active_signal = AttentionSignal.CONTRADICTION
        workspace.signal_source = "evaluation"
    if output.recommendation == "REPLAN":
        workspace.active_signal = AttentionSignal.STAGNATION
        workspace.signal_source = "evaluation"
    elif output.recommendation == "ESCALATE":
        workspace.active_signal = AttentionSignal.LOW_CONFIDENCE
        workspace.signal_source = "evaluation"
    elif output.recommendation == "TERMINATE":
        workspace.active_signal = AttentionSignal.TASK_COMPLETE
        workspace.signal_source = "evaluation"

    workspace.steps_taken.append("EVALUATE")
    print(
        f"  [Evaluation] confidence={workspace.confidence:.2f} "
        f"recommendation={output.recommendation}"
    )

    boundary = assess_knowledge_boundary(workspace)
    if boundary != KnowledgeBoundary.WITHIN:
        print(f"  [Boundary] operating at: {boundary.value}")


# --- Format helpers ---


def format_memory_query(workspace: CognitiveWorkspace) -> str:
    return (
        f"Search for past experience related to these entities (call "
        f"search_nodes once per individual keyword): {workspace.extracted_entities}. "
        f"Task type: {workspace.task_type.value}. Query: {workspace.raw_query}"
    )


def format_planning_input(workspace: CognitiveWorkspace) -> str:
    return json.dumps(
        {
            "task_type": workspace.task_type.value,
            "entities": workspace.extracted_entities,
            "complexity": workspace.complexity_estimate,
            "ambiguities": workspace.ambiguities,
            "memory_hits": workspace.memory_hits,
            "failed_approaches": workspace.failed_approaches,
        }
    )


def format_execution_input(workspace: CognitiveWorkspace) -> str:
    current_goal = workspace.sub_goals[0] if workspace.sub_goals else workspace.raw_query
    return json.dumps(
        {
            "sub_goal": current_goal,
            "context": {
                "task": workspace.raw_query,
                "strategy": workspace.current_strategy.value,
                "prior_findings": [f.content[:150] for f in workspace.findings[-3:]],
            },
        }
    )


def format_evaluation_input(workspace: CognitiveWorkspace) -> str:
    return json.dumps(
        {
            "task": workspace.raw_query,
            "current_strategy": workspace.current_strategy.value,
            "latest_finding": (workspace.findings[-1].model_dump() if workspace.findings else None),
            "all_findings_count": len(workspace.findings),
            "confidence": workspace.confidence,
            "confidence_trend": workspace.confidence_trend[-5:],
            "steps_taken": workspace.steps_taken[-5:],
            "remaining_sub_goals": workspace.sub_goals,
        }
    )


# --- Final synthesis (turns workspace findings into a readable answer) ---


class SynthesizedAnswer(BaseModel):
    answer: str


synthesis_agent = Agent(
    name="Answer Synthesizer",
    instructions="""Given a diagnostic workspace (task, strategy used, and
    findings gathered), write a concise, direct answer to the original
    query -- the way a senior engineer would answer in a chat message.
    State the most likely root cause and recommended fix based on the
    findings. If findings indicate a prior "obvious" fix was already
    ruled out, say so explicitly rather than re-suggesting it. If
    confidence is low or findings are weak/off-target, say so plainly
    instead of presenting a guess as fact.""",
    output_type=SynthesizedAnswer,
)


async def synthesize_answer(workspace: CognitiveWorkspace) -> str:
    findings_text = "\n".join(
        f"- {f.content} (source: {f.source}, relevance: {f.relevance_score:.2f}, note: {f.quality_note})"
        for f in workspace.findings
    )
    synthesis_input = json.dumps(
        {
            "query": workspace.raw_query,
            "task_type": workspace.task_type.value,
            "strategy_used": workspace.current_strategy.value,
            "findings": findings_text,
            "confidence": workspace.confidence,
            "failed_approaches": workspace.failed_approaches,
        }
    )
    result = await Runner.run(synthesis_agent, input=synthesis_input)
    return result.final_output.answer


async def record_experience(workspace: CognitiveWorkspace):
    summary = (
        f"Record this completed question. Query: {workspace.raw_query}. "
        f"Task type: {workspace.task_type.value}. "
        f"Strategy used: {workspace.current_strategy.value}. "
        f"Final confidence: {workspace.confidence:.2f}. "
        f"Failed approaches: {workspace.failed_approaches or 'none'}. "
        f"Findings summary: {'; '.join(f.content[:150] for f in workspace.findings[-3:])}"
    )
    result = await Runner.run(memory_agent, input=summary)
    print(f"  [Memory] recorded experience: {result.final_output}")


# --- The cognitive loop ---


async def run_cognitive_agent(
    query: str,
    max_iterations: int = 8,
    confidence_threshold: float = 0.8,
    max_cognitive_steps: int = 6,
) -> dict:
    workspace = CognitiveWorkspace(raw_query=query)

    async with memory_server, make_retrieval_server() as retrieval_server:
        bound_execution_agent = execution_agent.clone(mcp_servers=[retrieval_server])

        for i in range(max_iterations):
            workspace.iteration_count = i
            print(f"\n=== Iteration {i + 1}/{max_iterations} ===")

            for step in range(max_cognitive_steps):
                next_module = route_attention(workspace)
                print(f"  Routing -> {next_module}")

                if next_module == "FAST_RESPOND":
                    return await _finish(workspace, "fast_respond")

                if next_module == "RESPOND":
                    # Same guard as the outer convergence check: don't let a
                    # TASK_COMPLETE signal (from evaluation recommending
                    # TERMINATE) short-circuit a decompose plan that still has
                    # untested hypotheses queued up.
                    if workspace.current_strategy == StrategyType.DECOMPOSE and workspace.sub_goals:
                        print("  [Guard] plan has untested sub-goals left; overriding early RESPOND")
                        workspace.active_signal = AttentionSignal.NONE
                        continue
                    gate = check_confidence_gate(workspace)
                    reason = "respond" if gate != GateDecision.SIGNAL_UNCERTAINTY else "signal_uncertainty"
                    return await _finish(workspace, reason)

                if next_module == "ESCALATE":
                    return await _finish(workspace, "escalate")

                if next_module == "PERCEIVE":
                    result = await Runner.run(perception_agent, input=workspace.raw_query)
                    update_workspace_perception(workspace, result)

                elif next_module == "MEMORY":
                    result = await Runner.run(memory_agent, input=format_memory_query(workspace))
                    update_workspace_memory(workspace, result)

                elif next_module in ("PLAN", "META_PLAN"):
                    if next_module == "META_PLAN":
                        print("  [Meta-Plan] previous strategy failed, trying alternative")
                    result = await Runner.run(planning_agent, input=format_planning_input(workspace))
                    update_workspace_plan(workspace, result)
                    # The signal that routed us here (STAGNATION/CONTRADICTION/
                    # LOW_CONFIDENCE) has now been acted on with a fresh plan.
                    # Clear it so the next routing call actually executes that
                    # plan instead of re-triggering the same corrective branch
                    # forever -- these three signals are deliberately excluded
                    # from the blanket reset below, so nothing else clears them.
                    workspace.active_signal = AttentionSignal.NONE

                elif next_module == "EXECUTE":
                    result = await Runner.run(bound_execution_agent, input=format_execution_input(workspace))
                    update_workspace_execution(workspace, result)

                elif next_module == "EVALUATE":
                    result = await Runner.run(evaluation_agent, input=format_evaluation_input(workspace))
                    update_workspace_evaluation(workspace, result)
                    if workspace.active_signal == AttentionSignal.TASK_COMPLETE:
                        break

                if workspace.active_signal not in (
                    AttentionSignal.STAGNATION,
                    AttentionSignal.CONTRADICTION,
                    AttentionSignal.LOW_CONFIDENCE,
                ):
                    workspace.active_signal = AttentionSignal.NONE

            # Code-level guard (not just a prompt instruction): a decompose
            # plan exists specifically to test multiple distinct hypotheses,
            # so don't let a high confidence score on the hypotheses tested
            # SO FAR short-circuit the ones still queued up.
            plan_exhausted = not (workspace.current_strategy == StrategyType.DECOMPOSE and workspace.sub_goals)
            if workspace.confidence >= confidence_threshold and plan_exhausted:
                print(f"\nConverged at confidence {workspace.confidence:.2f}")
                return await _finish(workspace, "confidence_threshold_reached")

        return await _finish(workspace, "max_iterations_reached")


async def _finish(workspace: CognitiveWorkspace, stop_reason: str) -> dict:
    await record_experience(workspace)
    gate = check_confidence_gate(workspace)
    boundary = assess_knowledge_boundary(workspace)
    answer = await synthesize_answer(workspace)
    return {
        "query": workspace.raw_query,
        "answer": answer,
        "task_type": workspace.task_type.value,
        "strategy": workspace.current_strategy.value,
        "confidence": workspace.confidence,
        "confidence_gate": gate.value,
        "knowledge_boundary": boundary.value,
        "stop_reason": stop_reason,
        "iterations": workspace.iteration_count + 1,
        "steps_taken": workspace.steps_taken,
        "failed_approaches": workspace.failed_approaches,
        "findings": [f.model_dump() for f in workspace.findings],
    }
