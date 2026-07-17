import math

def calculate(expression):
    try:
        allowed = {
            "__builtins__": None,
            "sqrt": math.sqrt,
            "pow": pow,
            "abs": abs,
            "round": round,
            "pi": math.pi,
            "e": math.e,
        }

        result = eval(expression, allowed)

        return {
            "response": str(result),
            "provider": "Calculator"
        }

    except Exception:
        return None