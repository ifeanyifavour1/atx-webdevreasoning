import json
import sys
from pathlib import Path
from strategies.self_consistency import SelfConsistency
from strategies.plan_and_execute import PlanAndExecute
from strategies.program_of_thought import ProgramOfThought

strats = {
    "sc": SelfConsistency(),
    "pe": PlanAndExecute(),
    "pot": ProgramOfThought()
}

golden = json.loads(Path("eval/golden_set.json").read_text())


def demo_single(problem_text, problem_id="demo"):
    """run all 3 strategies on one problem so you can see the difference"""
    print(f"\nProblem: {problem_text}\n")

    for key, strat in strats.items():
        print(f"\n{'='*60}")
        print(f"Strategy: {strat.name()}")
        print(f"{'='*60}")
        result = strat.solve(problem_text, problem_id=problem_id)
        print(f"Answer: {result['answer']}")
        print(f"Tokens in: {result['trace']['tokens_in']}")
        print(f"Tokens out: {result['trace']['tokens_out']}")
        print(f"Latency: {result['trace']['total_latency']}s")


def demo_from_golden(index=0):
    """pick a problem from golden set and run all strategies on it"""
    prob = golden[index]
    print(f"Problem ID: {prob['id']}")
    print(f"Expected answer: {prob['answer']}")
    demo_single(prob["problem"], prob["id"])


def interactive():
    print("ATX Reasoning Lab - Interactive Mode")
    print("type a math problem or 'quit' to exit\n")

    while True:
        q = input("Problem: ").strip()
        if not q or q.lower() in ["quit", "exit", "q"]:
            break
        demo_single(q)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "demo":
            idx = int(sys.argv[2]) if len(sys.argv) > 2 else 0
            demo_from_golden(idx)
        elif sys.argv[1] == "interactive":
            interactive()
        else:
            print("Usage:")
            print("  python main.py demo [index]  - run all strategies on one golden set problem")
            print("  python main.py interactive   - type your own problems")
    else:
        # default: demo on first problem
        demo_from_golden(0)
