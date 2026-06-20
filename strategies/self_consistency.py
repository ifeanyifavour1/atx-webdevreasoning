import ollama
import os
import re
from strategies.base import Strategy
from observability.tracer import Tracer
from dotenv import load_dotenv

load_dotenv()
MODEL = os.getenv("SOLVER_MODEL", "llama3.2:3b")
NUM_SAMPLES = int(os.getenv("NUM_SAMPLES", 5))


class SelfConsistency(Strategy):

    def name(self):
        return "self_consistency"

    def solve(self, problem, problem_id="unknown"):
        tracer = Tracer(self.name(), problem_id)
        answers = []

        for i in range(NUM_SAMPLES):
            prompt = f"""Solve this math problem step by step. At the very end write the final number after "ANSWER:".

Problem: {problem}

Solution:"""

            resp = ollama.chat(
                model=MODEL,
                messages=[{"role": "user", "content": prompt}],
                options={"temperature": 0.7}
            )
            text = resp["message"]["content"]
            tok_in = resp.get("prompt_eval_count", 0)
            tok_out = resp.get("eval_count", 0)
            tracer.log_llm_call(prompt, text, tok_in, tok_out)

            num = self._get_number(text)
            answers.append(num)
            tracer.log_step("sample", f"sample {i+1}: got {num}")

        # pick the most common answer
        final = self._vote(answers)
        tracer.log_step("majority_vote", f"answers: {answers}, picked: {final}")

        trace = tracer.finish(final)
        return {"answer": final, "trace": trace}

    def _get_number(self, text):
        # first try ANSWER: pattern
        m = re.search(r'ANSWER:\s*([\-]?\d+[\.]?\d*)', text)
        if m:
            return self._to_num(m.group(1))
        # fallback to last number in text
        nums = re.findall(r'[\-]?\d+[\.]?\d*', text)
        if nums:
            return self._to_num(nums[-1])
        return None

    def _to_num(self, s):
        try:
            f = float(s)
            return int(f) if f == int(f) else f
        except:
            return None

    def _vote(self, answers):
        valid = [a for a in answers if a is not None]
        if not valid:
            return None
        counts = {}
        for a in valid:
            counts[a] = counts.get(a, 0) + 1
        return max(counts, key=counts.get)
