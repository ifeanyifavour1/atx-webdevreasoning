import json
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path
from strategies.self_consistency import SelfConsistency
from strategies.plan_and_execute import PlanAndExecute
from strategies.program_of_thought import ProgramOfThought

GOLDEN_SET = json.loads(Path("eval/golden_set.json").read_text())

ALL_STRATEGIES = [
    SelfConsistency(),
    PlanAndExecute(),
    ProgramOfThought()
]


def check_answer(predicted, expected):
    if predicted is None:
        return False
    try:
        return abs(float(predicted) - float(expected)) < 0.01
    except:
        return str(predicted).strip() == str(expected).strip()


def run_eval(strategies=None, problems=None):
    if strategies is None:
        strategies = ALL_STRATEGIES
    if problems is None:
        problems = GOLDEN_SET

    results = {}

    for strat in strategies:
        sname = strat.name()
        results[sname] = []
        correct = 0
        total = len(problems)

        print(f"\n{'='*60}")
        print(f"Running: {sname}")
        print(f"{'='*60}")

        for i, prob in enumerate(problems):
            pid = prob["id"]
            question = prob["problem"]
            expected = prob["answer"]

            print(f"\n[{i+1}/{total}] {pid}: {question[:50]}...")

            try:
                out = strat.solve(question, problem_id=pid)
                predicted = out["answer"]
            except Exception as e:
                print(f"  ERROR: {str(e)}")
                predicted = None

            got_it = check_answer(predicted, expected)
            if got_it:
                correct += 1

            tag = "CORRECT" if got_it else "WRONG"
            print(f"  Expected: {expected} | Got: {predicted} | {tag}")

            results[sname].append({
                "problem_id": pid,
                "expected": expected,
                "predicted": predicted,
                "correct": got_it
            })

        acc = round(correct / total * 100, 1)
        print(f"\n{sname}: {correct}/{total} = {acc}%")

    return results


def save_results(results, path="results/eval_results.json"):
    Path("results").mkdir(exist_ok=True)
    with open(path, "w") as f:
        json.dump(results, f, indent=2, default=str)
    print(f"\nSaved to {path}")


if __name__ == "__main__":
    results = run_eval()
    save_results(results)
