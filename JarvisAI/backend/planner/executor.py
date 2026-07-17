from browser.browser_agent import (
    start_browser,
    open_url,
    click_text,
    press_key,
    scroll_down,
    scroll_up,
    read_page,
    current_url,
    refresh,
    go_back,
    screenshot,
    search,
    type_keyboard,
    fill_field,
)


def execute(plan):

    last = None
    steps_done = []

    for step in plan:

        action = step.get("action", "").lower()

        # ---------------- OPEN ----------------

        if action == "open":

            last = open_url(step["target"])
            steps_done.append(f"Opened {step['target']}")

        # ---------------- CLICK ----------------

        elif action == "click":

            last = click_text(step["target"])
            steps_done.append(f"Clicked '{step['target']}'")

        # ---------------- SEARCH ----------------

        elif action == "search":

            last = search(step["target"])
            steps_done.append(f"Searched for '{step['target']}'")

        # ---------------- TYPE ----------------

        elif action == "type":

            target = step.get("target")
            value = step.get("value") or step.get("text")

            if target and value:
                # e.g. {"action": "type", "target": "username", "value": "x@y.com"}
                last = fill_field(target, value)
                steps_done.append(f"Filled '{target}'")

            else:
                text_to_type = value or target

                if text_to_type:
                    last = type_keyboard(text_to_type)
                    steps_done.append(f"Typed '{text_to_type}'")
                else:
                    last = {
                        "provider": "Browser Agent",
                        "response": "Planner gave a 'type' step with no text to type — skipped.",
                    }
                    steps_done.append("Skipped an empty type step")

        # ---------------- PRESS ----------------

        elif action == "press":

            last = press_key(step["target"])
            steps_done.append(f"Pressed '{step['target']}'")

        # ---------------- SCROLL ----------------

        elif action == "scroll":

            direction = step.get("target", "down").lower()

            if direction == "up":
                last = scroll_up()
            else:
                last = scroll_down()

            steps_done.append(f"Scrolled {direction}")

        # ---------------- READ ----------------

        elif action == "read":

            last = read_page()
            steps_done.append(f"Read page (title: {last.get('response')})")

        # ---------------- URL ----------------

        elif action == "url":

            last = current_url()
            steps_done.append(f"Got current URL: {last.get('response')}")

        # ---------------- REFRESH ----------------

        elif action == "refresh":

            last = refresh()
            steps_done.append("Refreshed the page")

        # ---------------- BACK ----------------

        elif action == "back":

            last = go_back()
            steps_done.append("Went back")

        # ---------------- SCREENSHOT ----------------

        elif action == "screenshot":

            last = screenshot()
            steps_done.append("Took a screenshot")

    if not steps_done:
        return last

    numbered = "\n".join(f"{i+1}. {s}" for i, s in enumerate(steps_done))

    provider = last.get("provider", "Planner") if last else "Planner"

    return {
        "provider": provider,
        "response": numbered,
    }