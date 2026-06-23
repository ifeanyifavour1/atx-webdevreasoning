import json
import sys
import os
import math
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path


def load_results(path="results/eval_results.json"):
    return json.loads(Path(path).read_text())


def accuracy_per_strategy(results):
    accs = {}
    for sname, items in results.items():
        correct = sum(1 for i in items if i["correct"])
        total = len(items)
        accs[sname] = {"correct": correct, "total": total, "accuracy": round(correct/total, 4)}
    return accs


def wilson_ci(correct, total, z=1.96):
    """95% confidence interval using Wilson score"""
    if total == 0:
        return (0, 0)
    p = correct / total
    denom = 1 + z*z / total
    center = (p + z*z / (2*total)) / denom
    spread = z * math.sqrt((p*(1-p) + z*z/(4*total)) / total) / denom
    lo = max(0, center - spread)
    hi = min(1, center + spread)
    return (round(lo, 4), round(hi, 4))


def win_matrix(results):
    """for each pair of strategies, count how many problems each wins"""
    strats = list(results.keys())
    # build per-problem correctness lookup
    by_problem = {}
    for sname, items in results.items():
        for item in items:
            pid = item["problem_id"]
            if pid not in by_problem:
                by_problem[pid] = {}
            by_problem[pid][sname] = item["correct"]

    matrix = {}
    for s1 in strats:
        matrix[s1] = {}
        for s2 in strats:
            if s1 == s2:
                matrix[s1][s2] = "-"
                continue
            wins = 0
            for pid, scores in by_problem.items():
                if scores.get(s1, False) and not scores.get(s2, False):
                    wins += 1
            matrix[s1][s2] = wins

    return matrix


def cost_table(traces_dir="traces"):
    """read traces and compute per-strategy cost/latency"""
    stats = {}
    tdir = Path(traces_dir)

    for f in tdir.glob("*.jsonl"):
        for line in open(f, encoding="utf-8"):
            t = json.loads(line)
            sname = t["strategy"]
            if sname not in stats:
                stats[sname] = {
                    "total_tok_in": 0, "total_tok_out": 0,
                    "total_latency": 0, "num_problems": 0, "num_correct": 0
                }
            stats[sname]["total_tok_in"] += t.get("tokens_in", 0)
            stats[sname]["total_tok_out"] += t.get("tokens_out", 0)
            stats[sname]["total_latency"] += t.get("total_latency", 0)
            stats[sname]["num_problems"] += 1

    # load eval results to count correct
    if Path("results/eval_results.json").exists():
        results = json.loads(Path("results/eval_results.json").read_text())
        for sname, items in results.items():
            if sname in stats:
                stats[sname]["num_correct"] = sum(1 for i in items if i["correct"])

    return stats


def save_baseline(accs, path="results/baseline.json"):
    Path("results").mkdir(exist_ok=True)
    with open(path, "w") as f:
        json.dump(accs, f, indent=2)
    print(f"Baseline saved to {path}")


def print_report():
    results = load_results()
    accs = accuracy_per_strategy(results)

    print("\n" + "=" * 60)
    print("RESULTS TABLE (with 95% CI)")
    print("=" * 60)
    for sname, data in accs.items():
        lo, hi = wilson_ci(data["correct"], data["total"])
        print(f"  {sname}: {data['accuracy']*100:.1f}% ({data['correct']}/{data['total']}) CI: [{lo*100:.1f}%, {hi*100:.1f}%]")

    print("\n" + "=" * 60)
    print("WIN MATRIX")
    print("=" * 60)
    wm = win_matrix(results)
    strats = list(wm.keys())

    # header
    header = f"{'':>20}" + "".join(f"{s:>20}" for s in strats)
    print(header)
    for s1 in strats:
        row = f"{s1:>20}" + "".join(f"{str(wm[s1][s2]):>20}" for s2 in strats)
        print(row)

    print("\n" + "=" * 60)
    print("COST / LATENCY TABLE")
    print("=" * 60)
    ct = cost_table()
    for sname, data in ct.items():
        nc = data["num_correct"] or 1
        cost_per = round(data["total_latency"] / nc, 2)
        print(f"  {sname}:")
        print(f"    tokens in:  {data['total_tok_in']}")
        print(f"    tokens out: {data['total_tok_out']}")
        print(f"    wall clock: {round(data['total_latency'], 1)}s")
        print(f"    problems:   {data['num_problems']}")
        print(f"    correct:    {data['num_correct']}")
        print(f"    sec/correct:{cost_per}")

    # save baseline
    save_baseline(accs)

    # check against previous baseline
    baseline_path = Path("results/baseline.json")
    if baseline_path.exists():
        old = json.loads(baseline_path.read_text())
        print("\n" + "=" * 60)
        print("BASELINE COMPARISON")
        print("=" * 60)
        for sname, data in accs.items():
            if sname in old:
                delta = data["accuracy"] - old[sname]["accuracy"]
                direction = "+" if delta >= 0 else ""
                print(f"  {sname}: {direction}{delta*100:.1f}% vs baseline")


if __name__ == "__main__":
    print_report()
