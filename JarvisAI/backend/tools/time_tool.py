from datetime import datetime


def get_time(prompt):
    p = prompt.lower()

    now = datetime.now()

    if "time" in p:
        return {
            "response": now.strftime("%I:%M:%S %p"),
            "provider": "Time"
        }

    if "date" in p:
        return {
            "response": now.strftime("%d %B %Y"),
            "provider": "Time"
        }

    if "day" in p:
        return {
            "response": now.strftime("%A"),
            "provider": "Time"
        }

    return None
