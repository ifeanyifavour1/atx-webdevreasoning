import re

def calculate(expression):
    try:
        cleaned = expression.strip()
        # only allow numbers and basic math symbols
        if not re.match(r'^[\d\s\+\-\*\/\.\(\)]+$', cleaned):
            return f"Error: invalid expression '{cleaned}'"
        result = eval(cleaned)
        return str(round(result, 4))
    except Exception as e:
        return f"Error: {str(e)}"


if __name__ == "__main__":
    print(calculate("(15 + 27) * 3"))
    print(calculate("144 / 12"))
    print(calculate("25 * 4 - 30"))
