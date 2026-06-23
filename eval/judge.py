import json
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ollama
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
JUDGE_MODEL = os.getenv("JUDGE_MODEL", "tinyllama:latest")


def judge_answer(problem, expected, predicted):
    if predicted is None:
        return {"verdict": "incorrect", "reason": "no answer given"}

    prompt = f"""You are a math grading judge. Is the student answer correct?
Expected: {expected}
Student answered: {predicted}
Problem: {problem}

Reply with ONLY json: {{"verdict": "correct", "reason": "why"}} or {{"verdict": "incorrect", "reason": "why"}}
JSON:"""

    try:
        resp = ollama.chat(model=JUDGE_MODEL, messages=[{"role": "user", "content": prompt}])
        text = resp["message"]["content"].strip()
        s = text.find("{")
        e = text.rfind("}") + 1
        if s != -1 and e > s:
            data = json.loads(text[s:e])
            if "verdict" in data:
                return data
            return {"verdict": "correct" if str(predicted) == str(expected) else "incorrect",
                    "reason": "judge gave bad format"}
        return {"verdict": "correct" if str(predicted) == str(expected) else "incorrect",
                "reason": "could not parse judge response"}
    except:
        return {"verdict": "correct" if str(predicted) == str(expected) else "incorrect",
                "reason": "judge error"}


def run_judge_on_results(results_path="results/eval_results.json"):
    results = json.loads(Path(results_path).read_text())
    golden = json.loads(Path("eval/golden_set.json").read_text())
    prob_map = {p["id"]: p for p in golden}

    judge_results = {}

    for sname, items in results.items():
        print(f"\nJudging {sname}...")
        judge_results[sname] = []

        for item in items:
            pid = item["problem_id"]
            prob = prob_map.get(pid, {})
            expected = item["expected"]
            predicted = item["predicted"]

            verdict = judge_answer(prob.get("problem", ""), expected, predicted)
            print(f"  {pid}: predicted={predicted}, expected={expected} -> {verdict['verdict']}")

            judge_results[sname].append({
                "problem_id": pid,
                "expected": expected,
                "predicted": predicted,
                "programmatic": item["correct"],
                "judge_verdict": verdict["verdict"],
                "judge_reason": verdict["reason"]
            })

    Path("results").mkdir(exist_ok=True)
    with open("results/judge_results.json", "w") as f:
        json.dump(judge_results, f, indent=2, default=str)
    print("\nJudge results saved to results/judge_results.json")
    return judge_results


def sanity_check():
    if not Path("results/judge_results.json").exists():
        print("Run judge first: python eval/judge.py")
        return

    jdata = json.loads(Path("results/judge_results.json").read_text())

    print("\nJudge Sanity Check (first 8 examples per strategy):")
    print("=" * 60)

    for sname, items in jdata.items():
        agree = 0
        total = min(8, len(items))

        for item in items[:8]:
            prog = "correct" if item["programmatic"] else "incorrect"
            judge = item["judge_verdict"]
            match = prog == judge
            if match:
                agree += 1
            print(f"  {item['problem_id']}: programmatic={prog}, judge={judge} {'AGREE' if match else 'DISAGREE'}")

        pct = round(agree / total * 100, 1)
        print(f"\n  {sname} agreement: {agree}/{total} = {pct}%")
        print()


if __name__ == "__main__":
    run_judge_on_results()
    sanity_check()