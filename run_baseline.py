import asyncio
import json
from pathlib import Path

from baseline_agent import ask_baseline
from eval_queries import EVAL_QUERIES

OUT_PATH = Path(__file__).with_name("baseline_results.json")


async def main():
    results = []
    for case in EVAL_QUERIES:
        print(f"\n=== {case['id']} ===")
        print(f"Q: {case['query']}")
        answer = await ask_baseline(case["query"])
        print(f"A: {answer}")
        results.append({"id": case["id"], "query": case["query"], "answer": answer})

    OUT_PATH.write_text(json.dumps(results, indent=2))
    print(f"\nSaved to {OUT_PATH}")


if __name__ == "__main__":
    asyncio.run(main())
