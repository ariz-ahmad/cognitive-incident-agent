import asyncio
import json
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from baseline_agents import ask_cot, ask_react, ask_reflexion, ask_tot
from cognitive_agent import run_cognitive_agent
from eval_queries import EVAL_QUERIES

OUT_PATH = Path(__file__).with_name("comparison_results.json")

BASELINES = {
    "cot": ask_cot,
    "react": ask_react,
    "tot": ask_tot,
    "reflexion": ask_reflexion,
}


async def main():
    results = []
    for case in EVAL_QUERIES:
        print(f"\n{'#' * 70}\n# {case['id']}\n{'#' * 70}")
        print(f"Q: {case['query']}\n")
        row = {"id": case["id"], "query": case["query"], "why_it_matters": case["why_it_matters"]}

        for name, fn in BASELINES.items():
            print(f"--- {name} ---")
            answer = await fn(case["query"])
            print(answer[:400])
            print()
            row[f"baseline_{name}"] = answer

        print("--- cognitive agent ---")
        cog_result = await run_cognitive_agent(case["query"])
        print(f"\n{cog_result['answer']}")
        row["cognitive_answer"] = cog_result["answer"]
        row["cognitive_task_type"] = cog_result["task_type"]
        row["cognitive_strategy"] = cog_result["strategy"]
        row["cognitive_confidence"] = cog_result["confidence"]
        row["cognitive_confidence_gate"] = cog_result["confidence_gate"]
        row["cognitive_knowledge_boundary"] = cog_result["knowledge_boundary"]
        row["cognitive_stop_reason"] = cog_result["stop_reason"]
        row["cognitive_iterations"] = cog_result["iterations"]
        row["cognitive_num_findings"] = len(cog_result["findings"])

        results.append(row)

    OUT_PATH.write_text(json.dumps(results, indent=2))
    print(f"\n\nSaved to {OUT_PATH}")


if __name__ == "__main__":
    asyncio.run(main())
