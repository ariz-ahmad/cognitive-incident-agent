import asyncio
import json
from pathlib import Path

from baseline_agent import ask_baseline
from cognitive_agent import run_cognitive_agent
from eval_queries import EVAL_QUERIES

OUT_PATH = Path(__file__).with_name("comparison_results.json")


async def main():
    results = []
    for case in EVAL_QUERIES:
        print(f"\n{'#'*70}\n# {case['id']}\n{'#'*70}")
        print(f"Q: {case['query']}\n")

        print("--- BASELINE ---")
        baseline_answer = await ask_baseline(case["query"])
        print(baseline_answer)

        print("\n--- COGNITIVE AGENT ---")
        cognitive_result = await run_cognitive_agent(case["query"])
        print(f"\n{cognitive_result['answer']}")

        results.append(
            {
                "id": case["id"],
                "query": case["query"],
                "why_it_matters": case["why_it_matters"],
                "baseline_answer": baseline_answer,
                "cognitive_answer": cognitive_result["answer"],
                "cognitive_task_type": cognitive_result["task_type"],
                "cognitive_strategy": cognitive_result["strategy"],
                "cognitive_confidence": cognitive_result["confidence"],
                "cognitive_confidence_gate": cognitive_result["confidence_gate"],
                "cognitive_knowledge_boundary": cognitive_result["knowledge_boundary"],
                "cognitive_stop_reason": cognitive_result["stop_reason"],
                "cognitive_iterations": cognitive_result["iterations"],
                "cognitive_num_findings": len(cognitive_result["findings"]),
            }
        )

    OUT_PATH.write_text(json.dumps(results, indent=2))
    print(f"\n\nSaved to {OUT_PATH}")


if __name__ == "__main__":
    asyncio.run(main())
