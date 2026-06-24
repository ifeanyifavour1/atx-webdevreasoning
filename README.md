# ATX Reasoning Lab

An agentic reasoning system that solves math word problems using 3 competing strategies, then evaluates them rigorously with confidence intervals, win matrices, and structured traces. Built for the Machine Learning course (Task 4: Evaluation and Advanced Reasoning) at HITs, Tomsk State University.

## Architecture

```
                    +------------------+
                    |    main.py       |
                    +--------+---------+
                             |
              +--------------+--------------+
              |              |              |
     +--------v---+  +------v------+  +----v-----------+
     |   Self-     |  |  Plan-and-  |  |  Program-of-   |
     | Consistency |  |  Execute    |  |  Thought        |
     +------+------+  +-----+------+  +----+-----------+
            |              |              |
            +--------------+--------------+
                           |
                  +--------v--------+
                  | Shared Tools    |
                  | (calculator.py) |
                  +-----------------+
                           |
              +------------+------------+
              |                         |
     +--------v--------+    +----------v---------+
     | Eval Harness     |    | Observability      |
     | (harness, judge, |    | (tracer, replay)   |
     |  stats)          |    |                    |
     +------------------+    +--------------------+
```

## Strategies

### 1. Self-Consistency
Samples N=5 reasoning paths with temperature=0.7 and picks the most common answer via majority vote. Based on Wang et al. 2022. This is the simplest strategy and serves as a baseline.

### 2. Plan-and-Execute
A planner LLM creates a step-by-step plan first, then a separate executor prompt follows the plan to solve the problem. The executor can call the shared calculator tool. Based on Wang et al. 2023 (Plan-and-Solve).

### 3. Program-of-Thought (Advanced)
Instead of solving math in natural language, the model generates a Python program that computes the answer. The code is executed in a sandboxed subprocess with a 10-second timeout. Based on Chen et al. 2022. This separates reasoning from computation -- the LLM reasons about what to compute, but the actual math is done by Python.

## Benchmark

GSM8K-style math word problems (30 problems). I chose this because:
- Numerical answers make grading easy (exact match with tolerance)
- Problems are multi-step, so different strategies actually behave differently
- No ambiguity in what the correct answer is

The golden set is in `eval/golden_set.json` and was never shown to the model during prompt development.

## Metric

Numerical tolerance match: `abs(predicted - expected) < 0.01`. This fits because all answers are integers or simple decimals. For edge cases where the model outputs text instead of a number, the LLM judge provides a backup verdict.

## Models Used

| Role | Model | Size |
|------|-------|------|
| Solver | llama3.2:3b | 2.0 GB |
| Judge | tinyllama:latest | 637 MB |

Different models for solver and judge prevents collusion.

## Project Structure

```
atx-reasoning-lab/
├── strategies/
│   ├── base.py               -- Strategy interface (solve + name)
│   ├── self_consistency.py    -- majority vote over N samples
│   ├── plan_and_execute.py    -- planner + executor with calculator
│   └── program_of_thought.py  -- generates and runs Python code
├── tools/
│   └── calculator.py          -- shared calculator, used by all strategies
├── eval/
│   ├── golden_set.json        -- 30 held-out math problems
│   ├── harness.py             -- runs all strategies, grades answers
│   ├── judge.py               -- LLM judge + sanity check
│   └── stats.py               -- win matrix, CIs, cost table, baseline
├── observability/
│   ├── tracer.py              -- JSONL structured trace logger
│   └── replay.py              -- re-run a problem from a trace ID
├── main.py                    -- demo and interactive mode
├── .env                       -- model config
└── README.md
```

## How to Run

### Prerequisites
- Python 3.10+
- Ollama installed and running

### Setup
```bash
pip install ollama pydantic python-dotenv

ollama pull llama3.2:3b
ollama pull tinyllama:latest
```

### Run demo (all strategies on one problem)
```bash
python main.py demo 0
```

### Run full evaluation
```bash
python eval/harness.py
```

### Run LLM judge
```bash
python eval/judge.py
```

### Print stats (win matrix, CIs, cost table)
```bash
python eval/stats.py
```

### Replay a problem
```bash
python observability/replay.py self_consistency_gsm_01
python observability/replay.py self_consistency_gsm_01 plan_and_execute
```

## Results

(These tables get filled with real numbers after running `python eval/harness.py` and `python eval/stats.py`)

### Accuracy with 95% Confidence Intervals

| Strategy | Accuracy | 95% CI |
|----------|----------|--------|
| self_consistency | --% | [--%, --%] |
| plan_and_execute | --% | [--%, --%] |
| program_of_thought | --% | [--%, --%] |

### Win Matrix

|  | self_consistency | plan_and_execute | program_of_thought |
|--|-----------------|-----------------|-------------------|
| self_consistency | - | -- | -- |
| plan_and_execute | -- | - | -- |
| program_of_thought | -- | -- | - |

### Cost / Latency Table

| Strategy | Tokens In | Tokens Out | Wall Clock | Correct | Sec/Correct |
|----------|-----------|------------|------------|---------|-------------|
| self_consistency | -- | -- | --s | -- | -- |
| plan_and_execute | -- | -- | --s | -- | -- |
| program_of_thought | -- | -- | --s | -- | -- |

### Judge Sanity Check

Judge-human agreement on 8 examples per strategy: --%
(Programmatic grading is treated as human ground truth for the sanity check)

### Failure Taxonomy

| Failure Category | Count | Strategies Affected |
|-----------------|-------|-------------------|
| Wrong arithmetic | -- | -- |
| Answer not extracted | -- | -- |
| Code syntax error | -- | program_of_thought |
| Plan too vague | -- | plan_and_execute |
| Majority voted wrong | -- | self_consistency |
| Model hallucinated steps | -- | -- |
| Timeout | -- | program_of_thought |
| Missing ANSWER: tag | -- | -- |

### Trace Observation

(Write 1 paragraph after analyzing traces -- e.g. "Self-consistency used 5x more tokens than plan-and-execute but only improved accuracy by 3%, making it the least cost-efficient strategy per correct answer")

## .env

```
SOLVER_MODEL=llama3.2:3b
JUDGE_MODEL=tinyllama:latest
NUM_SAMPLES=5
```

## Author

Favour (ATX WebDevQuizy) - Computer Engineering, HITs, Tomsk State University
