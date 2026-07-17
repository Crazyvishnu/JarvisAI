import re
import threading

from llm import ask_llm
from tools.calculator import calculate
from tools.time_tool import get_time
from tools.apps import open_app
from tools.browser import browser_tool
from tools.files import file_tool
from tools.mail import email_tool
from tools.calendar import calendar_tool
from tools.telegram import telegram_tool
from tools.terminal import terminal_tool

from browser.browser_router import browser_router

from planner.planner import create_plan
from planner.executor import execute
import learning

from memory import get_memory, get_recent_messages, save_message

# Serializes any request that may drive the browser, so two overlapping
# /chat calls (e.g. a duplicate send from the frontend) can't interleave
# browser actions or race on the shared Playwright page.
_agent_lock = threading.Lock()

# Compound commands ("open X and search Y") must skip the simple router
# and go to the planner, which actually understands multi-step requests.
COMPOUND_KEYWORDS = (" and ", " then ", " search ")

# If a prompt clearly looks like a browser action but the planner fails,
# we should NOT silently fall back to the plain chat LLM (that produces
# confusing "here's how you'd do it" answers instead of doing it).
ACTION_KEYWORDS = (
    "open ", "click", "type ", "sign in", "log in", "login",
    "press", "scroll", "screenshot", "refresh", "go back",
    "read page", "current url", "search", "price", "cheapest",
    "lowest", "buy", "purchase", "cost of",
)

KNOWN_SITES = (
    "youtube", "amazon", "flipkart", "google", "gmail", "github",
    "linkedin", "facebook", "instagram", "x.com", "twitter", "reddit",
)


def looks_like_action(prompt):
    p = prompt.lower()
    return any(kw in p for kw in ACTION_KEYWORDS)


def _looks_like_browser_intent(prompt):
    p = prompt.strip().lower()

    if not p:
        return False

    # Direct browser command styles.
    if p.startswith((
        "open ", "search ", "click ", "type ", "press ",
        "scroll ", "refresh", "go back", "read page", "current url",
        "screenshot", "navigate to ", "go to ",
    )):
        return True

    # Compound browser command styles.
    if any(kw in p for kw in (" and ", " then ")) and any(
        token in p for token in ("open ", "search ", "click ", "type ", "press ")
    ):
        return True

    # Shopping actions that should be browser-first.
    if re.search(r"\b(lowest|cheapest|best)\s+price\b", p):
        return True

    if re.search(r"\bhow much\s+(?:is|does)\b", p):
        return True

    if any(word in p for word in ("buy ", "purchase ", "order ")):
        return True

    # Site-specific intent even without explicit 'open'.
    mentions_site = any(site in p for site in KNOWN_SITES)
    mentions_action = any(word in p for word in (
        "search", "find", "play", "watch", "login", "sign in", "click"
    ))

    return mentions_site and mentions_action


def is_math(text):
    text = text.strip()

    return bool(
        re.fullmatch(
            r"[0-9\.\+\-\*\/\(\)\%\s]+",
            text,
        )
    )


def _looks_like_general_question(prompt):
    lowered = prompt.strip().lower()

    if re.fullmatch(r"(hi+|hello+|hey+|yo+|sup|hii+|hlo)\b[!.?]*", lowered):
        return True

    if lowered in {"jarvis", "jarvis?", "good morning", "good evening", "good afternoon"}:
        return True

    return lowered.startswith(
        (
            "what ",
            "who ",
            "where ",
            "when ",
            "why ",
            "how ",
            "is ",
            "are ",
            "do ",
            "does ",
            "did ",
            "can ",
            "could ",
            "should ",
            "would ",
        )
    )


def _answer_from_memory(prompt):
    lowered = prompt.strip().lower()

    if lowered in {
        "what is my name",
        "who am i",
        "do you know my name",
        "what do you know about me",
    }:
        facts = get_memory("default")

        for fact in reversed(facts):
            fact_lower = fact.lower()

            if "name is" in fact_lower:
                return {
                    "provider": "Memory",
                    "response": fact,
                }

        if facts:
            return {
                "provider": "Memory",
                "response": facts[-1],
            }

        return {
            "provider": "Memory",
            "response": "I do not know your name yet. Tell me with: remember my name is ...",
        }

    return None


def _agent_core(prompt, history):
    """
    Same routing logic as before. `history` is only actually used by the
    final plain-chat LLM branch, but every branch's result still gets
    persisted by the outer agent() wrapper below.
    """

    print("Prompt:", prompt)

    # ---------------- Teach / Remember ----------------

    p_lower = prompt.strip().lower()

    if p_lower.startswith("remember") or p_lower.startswith("note that") or p_lower.startswith("note:"):

        lesson_text = re.sub(
            r"^(remember\s*[:,]?|note\s*that|note\s*:)\s*",
            "",
            prompt.strip(),
            flags=re.IGNORECASE,
        )

        learning.log_lesson(lesson_text)

        print("Lesson Saved:", lesson_text)

        return {
            "provider": "Memory",
            "response": f"Got it — I'll remember: {lesson_text}",
        }

    # ---------------- Terminal (confirmed execution) ----------------

    result = terminal_tool(prompt)

    if result:
        print("Terminal Tool")
        return result

    # ---------------- Project Files ----------------

    result = file_tool(prompt)

    if result:
        print("File Tool")
        return result

    # ---------------- Mail ----------------

    result = email_tool(prompt)

    if result:
        print("Mail Tool")
        return result

    # ---------------- Calendar ----------------

    result = calendar_tool(prompt)

    if result:
        print("Calendar Tool")
        return result

    # ---------------- Telegram ----------------

    result = telegram_tool(prompt)

    if result:
        print("Telegram Tool")
        return result

    # ---------------- Calculator ----------------

    if is_math(prompt):
        result = calculate(prompt)

        if result:
            print("Calculator")
            return result

    # ---------------- Time ----------------

    result = get_time(prompt)

    if result:
        print("Time Tool")
        return result

    # ---------------- Apps ----------------

    result = open_app(prompt)

    if result:
        print("App Tool")
        return result

    # ---------------- Plain Questions / Memory ----------------

    result = _answer_from_memory(prompt)

    if result:
        print("Memory Question")
        return result

    if _looks_like_general_question(prompt):
        print("LLM Question")
        return ask_llm(prompt, history=history)

    # ---------------- Browser Router / Planner (serialized) ----------------

    if not _looks_like_browser_intent(prompt):
        print("LLM Chat")
        return ask_llm(prompt, history=history)

    with _agent_lock:

        result = browser_router(prompt)

        if result:
            print("Browser Brain")
            return result

        is_compound = (
            prompt.lower().startswith("open ")
            and any(kw in prompt.lower() for kw in COMPOUND_KEYWORDS)
        )

        # ---------------- AI Planner ----------------

        plan = None

        try:

            plan = create_plan(prompt)

            print("AI Plan:")
            print(plan)

            result = execute(plan)

            if result:
                print("Planner Executed")
                return result

        except Exception as e:

            print("Planner Error:", e)

            learning.log_mistake(prompt, plan, e)

            if looks_like_action(prompt):
                return {
                    "provider": "Planner",
                    "response": (
                        "I couldn't figure out the exact browser steps for that. "
                        "Try rephrasing more simply, e.g. \"open github\", "
                        "\"click sign in\", \"type username as you@email.com\". "
                        "You can also teach me directly, e.g. "
                        "\"remember: on flipkart click Price -- Low to High to sort by price\"."
                    ),
                }

    # ---------------- LLM ----------------

    print("LLM")

    return ask_llm(prompt, history=history)


def agent(prompt, session_id="default"):
    """
    Public entry point. Wraps _agent_core with conversation memory:
    pulls the last few turns for this session so the LLM branch has
    context, then records both sides of this turn regardless of which
    tool ended up handling it (calculator, browser, planner, or chat).
    """

    history = get_recent_messages(session_id, limit=10)

    result = _agent_core(prompt, history)

    save_message(session_id, "user", prompt)
    save_message(session_id, "assistant", result.get("response", ""))

    return result
