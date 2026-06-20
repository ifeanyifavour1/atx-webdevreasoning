import ollama
import os
import re
import subprocess
import tempfile
from strategies.base import Strategy
from observability.tracer import Tracer
from dotenv import load_dotenv

load_dotenv()
MODEL = os.getenv("SOLVER_MODEL", "llama3.2:3b")


class ProgramOfThought(Strategy):

    def name(self):
        return "program_of_thought"

    def solve(self, problem, problem_id="unknown"):
        tracer = Tracer(self.name(), problem_id)

        prompt = f"""Write a short Python program to solve this math problem.
The program should print ONLY the final number, nothing else.
Do not use any imports. Just basic arithmetic.

Problem: {problem}

```python
"""

        resp = ollama.chat(model=MODEL, messages=[{"role": "user", "content": prompt}])
        text = resp["message"]["content"]
        tracer.log_llm_call(prompt, text,
                           resp.get("prompt_eval_count", 0),
                           resp.get("eval_count", 0))

        # pull out the python code
        code = self._extract_code(text)
        tracer.log_step("generated_code", code)

        # run it
        output = self._run_code(code)
        tracer.log_tool_call("python_exec", code, output)

        answer = self._get_number(output)
        trace = tracer.finish(answer)
        return {"answer": answer, "trace": trace}

    def _extract_code(self, text):
        # look for code between triple backticks
        m = re.search(r'```python\s*(.*?)```', text, re.DOTALL)
        if m:
            return m.group(1).strip()
        m = re.search(r'```\s*(.*?)```', text, re.DOTALL)
        if m:
            return m.group(1).strip()
        # no backticks, grab lines that look like code
        lines = []
        for line in text.split('\n'):
            s = line.strip()
            if s and not s.startswith('#'):
                if any(c in s for c in '=+-*/()') or 'print' in s:
                    lines.append(line)
        return '\n'.join(lines) if lines else text

    def _run_code(self, code):
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
                f.write(code)
                tmp = f.name
            result = subprocess.run(
                ['python', tmp],
                capture_output=True, text=True, timeout=10
            )
            os.unlink(tmp)
            if result.returncode == 0:
                return result.stdout.strip()
            else:
                return f"Error: {result.stderr.strip()[:200]}"
        except subprocess.TimeoutExpired:
            return "Error: timed out"
        except Exception as e:
            return f"Error: {str(e)}"

    def _get_number(self, text):
        if not text or text.startswith("Error"):
            return None
        nums = re.findall(r'[\-]?\d+[\.]?\d*', text)
        if nums:
            try:
                f = float(nums[-1])
                return int(f) if f == int(f) else f
            except:
                return None
        return None
