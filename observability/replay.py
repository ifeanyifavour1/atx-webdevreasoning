import json
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path
from strategies.self_consistency import SelfConsistency
from strategies.plan_and_execute import PlanAndExecute
from strategies.program_of_thought import ProgramOfThought

TRACES_DIR = Path("traces")

strat_map = {
    "self_consistency": SelfConsistency(),
    "plan_and_execute": PlanAndExecute(),
    "program_of_thought": ProgramOfThought()
}

golden = json.loads(Path("eval/golden_set.json").read_text())
problems_by_id = {p["id"]: p for p in golden}


def find_trace(trace_id):
    for f in TRACES_DIR.glob("*.jsonl"):
        for line in open(f, encoding="utf-8"):
            t = json.loads(line)
            if t["trace_id"] == trace_id:
                return t
    return None


def replay(trace_id, strategy_override=None):
    original = find_trace(trace_id)
    if not original:
        print(f"Trace '{trace_id}' not found")
        return

    pid = original["problem_id"]
    if pid not in problems_by_id:
        print(f"Problem '{pid}' not in golden set")
        return

    problem = problems_by_id[pid]
    sname = strategy_override or original["strategy"]

    if sname not in strat_map:
        print(f"Unknown strategy '{sname}'")
        return

    print(f"Replaying {pid} with {sname}...")
    print(f"Original answer: {original['answer']}")
    print(f"Expected answer: {problem['answer']}")
    print()

    strat = strat_map[sname]
    result = strat.solve(problem["problem"], problem_id=pid)

    print(f"\nNew answer: {result['answer']}")
    print(f"Expected:   {problem['answer']}")

    if str(result['answer']) == str(original['answer']):
        print("Same as original")
    else:
        print("DIFFERENT from original")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python observability/replay.py <trace_id> [strategy]")
        print("Example: python observability/replay.py self_consistency_gsm_01 plan_and_execute")
        sys.exit(1)

    tid = sys.argv[1]
    override = sys.argv[2] if len(sys.argv) > 2 else None
    replay(tid, override)
