import json
import time
import os
from pathlib import Path
from datetime import datetime

TRACES_DIR = Path("traces")
TRACES_DIR.mkdir(exist_ok=True)


class Tracer:
    def __init__(self, strategy_name, problem_id):
        self.strategy = strategy_name
        self.problem_id = problem_id
        self.events = []
        self.start = time.time()
        self.tok_in = 0
        self.tok_out = 0

    def log_llm_call(self, prompt, response, tokens_in=0, tokens_out=0):
        elapsed = round(time.time() - self.start, 3)
        self.tok_in += tokens_in
        self.tok_out += tokens_out
        self.events.append({
            "ts": datetime.now().isoformat(),
            "strategy": self.strategy,
            "problem_id": self.problem_id,
            "step_type": "llm_call",
            "inputs": prompt[:300],
            "outputs": response[:300],
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "latency": elapsed
        })

    def log_tool_call(self, tool_name, tool_input, tool_output):
        elapsed = round(time.time() - self.start, 3)
        self.events.append({
            "ts": datetime.now().isoformat(),
            "strategy": self.strategy,
            "problem_id": self.problem_id,
            "step_type": "tool_call",
            "tool": tool_name,
            "inputs": str(tool_input)[:300],
            "outputs": str(tool_output)[:300],
            "latency": elapsed
        })

    def log_step(self, step_type, details):
        elapsed = round(time.time() - self.start, 3)
        self.events.append({
            "ts": datetime.now().isoformat(),
            "strategy": self.strategy,
            "problem_id": self.problem_id,
            "step_type": step_type,
            "details": str(details)[:500],
            "latency": elapsed
        })

    def finish(self, answer):
        total = round(time.time() - self.start, 3)
        trace = {
            "trace_id": f"{self.strategy}_{self.problem_id}",
            "strategy": self.strategy,
            "problem_id": self.problem_id,
            "answer": str(answer),
            "tokens_in": self.tok_in,
            "tokens_out": self.tok_out,
            "total_latency": total,
            "events": self.events
        }
        # append to jsonl
        out = TRACES_DIR / f"{self.strategy}_traces.jsonl"
        with open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps(trace) + "\n")
        return trace
