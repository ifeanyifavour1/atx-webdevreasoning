import ollama
import os
import re
from strategies.base import Strategy
from tools.calculator import calculate
from observability.tracer import Tracer
from dotenv import load_dotenv

load_dotenv()
MODEL = os.getenv("SOLVER_MODEL", "llama3.2:3b")


class PlanAndExecute(Strategy):

    def name(self):
        return "plan_and_execute"

    def solve(self, problem, problem_id="unknown"):
        tracer = Tracer(self.name(), problem_id)

        # step 1 - planner makes a plan
        plan_prompt = f"""Break this math problem into simple numbered steps.
Each step should be one calculation or action.
Do NOT solve it, just list the steps.

Problem: {problem}

Plan:"""

        resp = ollama.chat(model=MODEL, messages=[{"role": "user", "content": plan_prompt}])
        plan = resp["message"]["content"]
        tracer.log_llm_call(plan_prompt, plan,
                           resp.get("prompt_eval_count", 0),
                           resp.get("eval_count", 0))
        tracer.log_step("plan_created", plan[:300])

        # step 2 - executor follows the plan
        exec_prompt = f"""Follow the plan below to solve this math problem.
For any calculation, write CALC: <expression> on its own line.
At the very end write the final number after "ANSWER:".

Problem: {problem}

Plan:
{plan}

Now solve it step by step:"""

        resp = ollama.chat(model=MODEL, messages=[{"role": "user", "content": exec_prompt}])
        solution = resp["message"]["content"]
        tracer.log_llm_call(exec_prompt, solution,
                           resp.get("prompt_eval_count", 0),
                           resp.get("eval_count", 0))

        # run any CALC: expressions through the calculator
        calc_lines = re.findall(r'CALC:\s*(.+)', solution)
        for expr in calc_lines:
            result = calculate(expr.strip())
            tracer.log_tool_call("calculator", expr.strip(), result)

        tracer.log_step("executed", solution[:300])

        answer = self._get_number(solution)
        trace = tracer.finish(answer)
        return {"answer": answer, "trace": trace}

    def _get_number(self, text):
        m = re.search(r'ANSWER:\s*([\-]?\d+[\.]?\d*)', text)
        if m:
            return self._to_num(m.group(1))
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
