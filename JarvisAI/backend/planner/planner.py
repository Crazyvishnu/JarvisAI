import json
import re
from llm import ask_llm
import learning

SYSTEM_PROMPT = """
You are a JSON-only browser automation planner. You are NOT a chat
assistant and must NEVER explain, apologize, simulate, or write guides.

Convert the user's request into JSON actions. Respond with ONLY a JSON
array — nothing else. No prose. No markdown fences. No "Note:", no
"Here's how", no simulation. If you write anything other than a raw
JSON array, you have failed the task.


Supported actions and their EXACT required keys:

{"action": "open", "target": "<site name, e.g. youtube>"}
{"action": "search", "target": "<search query>"}
{"action": "click", "target": "<visible text of the button/link>"}
{"action": "type", "target": "<field name, e.g. username, password, email, search>", "value": "<exact text to enter>"}
{"action": "press", "target": "<key name, e.g. enter, tab, escape>"}
{"action": "scroll", "target": "up" or "down"}
{"action": "read"}
{"action": "url"}
{"action": "refresh"}
{"action": "back"}
{"action": "screenshot"}

Rules:
- NEVER invent other key names (no "text", "rate", "input", etc). "type" always uses exactly "target" and "value".
- "target" for "type" describes WHICH field (username/password/email/search/etc), never the text itself.
- "value" for "type" is the literal text to type into that field.
- If a step doesn't need a value (e.g. read, url, refresh, back, screenshot), omit "target"/"value" entirely.
- If the request is vague or incomplete, make your best reasonable guess at the steps rather than refusing. Never ask a clarifying question — always output your best-guess JSON plan.
- NEVER paste an entire natural-language question into "search". Extract just the product/topic name.
- Any request about a product's price — phrased with "find", "search", "get", "show", "what's", or no verb at all ("lowest price of X", "cheapest X", "how much is X") — is a shopping request, not a chat question. Never answer these from general knowledge; always produce a browser plan.
- If the user names a specific shopping site, open that site. If NO site is named, default to opening "amazon" — do not ask which site, just pick amazon.
- If the user asks for the "lowest price", "cheapest", "best price", "how much", or similar for a product, decompose it into: (1) open the site (named or defaulted to amazon), (2) search the plain product name, (3) click a sort/filter option that would surface the cheapest result (e.g. "Price -- Low to High"). Do not search the full phrase "lowest price of X" — search just "X".
- Similarly, "highest rated X" -> search "X" then click a rating-sort option; "newest X" -> search "X" then click a newest/latest-sort option.

Examples:

User:
Open YouTube and search cats

Output:
[
  {"action": "open", "target": "youtube"},
    {"action": "search", "target": "cats"}
]

User:
Open YouTube and search cats and play the first video

Output:
[
    {"action": "open", "target": "youtube"},
    {"action": "search", "target": "cats"},
    {"action": "click", "target": "first video"}
]

User:
Open Flipkart and search least lowest price of iPhone 16 Pro Max

Output:
[
  {"action": "open", "target": "flipkart"},
  {"action": "search", "target": "iPhone 16 Pro Max"},
  {"action": "click", "target": "Price -- Low to High"}
]

User:
find lowest price of iphone 16 pro max

Output:
[
  {"action": "open", "target": "amazon"},
  {"action": "search", "target": "iPhone 16 Pro Max"},
  {"action": "click", "target": "Price: Low to High"}
]

User:
Type username as john@example.com and password 12345 and click sign in

Output:
[
  {"action": "type", "target": "username", "value": "john@example.com"},
  {"action": "type", "target": "password", "value": "12345"},
  {"action": "click", "target": "sign in"}
]

User:
Press enter

Output:
[
  {"action": "press", "target": "enter"}
]

User:
Sign in to github with username vishnu and password 12345

Output:
[
  {"action": "open", "target": "github"},
  {"action": "click", "target": "sign in"},
  {"action": "type", "target": "username", "value": "vishnu"},
  {"action": "type", "target": "password", "value": "12345"},
  {"action": "click", "target": "sign in"}
]

REMEMBER: output raw JSON only. Never write a guide, a simulation, or
an explanation, even for login/credential requests — those are still
browser actions to output as JSON, not advice to give.
"""

REPAIR_PROMPT = """
Your previous response was supposed to be ONLY a raw JSON array of
browser actions, but it was invalid. Here is what you sent:

{bad_output}

This is not acceptable. Respond again with ONLY a valid JSON array,
following the exact schema below, and nothing else — no explanation,
no markdown fences.

{schema}

User request:
{prompt}
"""


def _extract_json_array(raw):
    raw = raw.strip()
    raw = re.sub(r"^```(json)?", "", raw, flags=re.IGNORECASE).strip()
    raw = re.sub(r"```$", "", raw).strip()

    match = re.search(r"\[.*\]", raw, flags=re.DOTALL)

    if not match:
        return None

    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def _youtube_play_target(prompt):
    lowered = prompt.lower()

    if "youtube" not in lowered:
        return None

    if not re.search(r"\bplay\b|\bfirst song\b|\bfirst video\b|\bfirst result\b", lowered):
        return None

    ordinal_patterns = [
        (r"\bfirst\b", "first"),
        (r"\b1st\b", "first"),
        (r"\bsecond\b", "second"),
        (r"\b2nd\b", "second"),
        (r"\bthird\b", "third"),
        (r"\b3rd\b", "third"),
        (r"\bfourth\b", "fourth"),
        (r"\b4th\b", "fourth"),
        (r"\bfifth\b", "fifth"),
        (r"\b5th\b", "fifth"),
        (r"\bsixth\b", "sixth"),
        (r"\b6th\b", "sixth"),
        (r"\bseventh\b", "seventh"),
        (r"\b7th\b", "seventh"),
        (r"\beighth\b", "eighth"),
        (r"\b8th\b", "eighth"),
        (r"\bninth\b", "ninth"),
        (r"\b9th\b", "ninth"),
        (r"\btenth\b", "tenth"),
        (r"\b10th\b", "tenth"),
    ]

    for pattern, ordinal in ordinal_patterns:
        if re.search(pattern, lowered):
            return ordinal

    numeric_match = re.search(r"\b([1-9]\d?)(?:st|nd|rd|th)?\b", lowered)

    if numeric_match:
        position = int(numeric_match.group(1))

        if position == 1:
            return "first"

        if position == 2:
            return "second"

        if position == 3:
            return "third"

        if position == 4:
            return "fourth"

        if position == 5:
            return "fifth"

        if position == 6:
            return "sixth"

        if position == 7:
            return "seventh"

        if position == 8:
            return "eighth"

        if position == 9:
            return "ninth"

        if position == 10:
            return "tenth"

        return f"{position}th"

    return "first"


def _heuristic_plan(prompt):
    """
    Last-resort rule-based parser. Used only if the LLM planner fails
    twice. Handles common phrasings directly so the assistant still
    DOES something instead of giving up.
    """

    clauses = re.split(r"\s+and\s+|\s+then\s+", prompt, flags=re.IGNORECASE)

    plan = []

    youtube_target = _youtube_play_target(prompt)

    if youtube_target:
        search_match = re.search(
            r"\bsearch\s+(.+?)(?=\s+and\s+play\b|\s+and\s+first\s+song\b|\s+and\s+first\s+video\b|$)",
            prompt,
            flags=re.IGNORECASE,
        )

        if search_match:
            query = search_match.group(1).strip()

            if query:
                plan.append({"action": "open", "target": "youtube"})
                plan.append({"action": "search", "target": query})
                plan.append({"action": "click", "target": f"{youtube_target} video"})
                return plan

    for clause in clauses:

        c = clause.strip()
        cl = c.lower()

        if not c:
            continue

        if cl.startswith("open "):
            plan.append({"action": "open", "target": c[5:].strip()})
            continue

        # Any phrasing of a price/shopping request — "find lowest price of X",
        # "search cheapest X", "how much is X", "X lowest price" — regardless
        # of which verb (or no verb) introduces it. Defaults to Amazon if no
        # site was named anywhere else in the prompt.
        price_match = re.search(
            r"(?:least|lowest|cheapest|best)\s+price\s+of\s+(.+)",
            cl,
        )
        if price_match:
            product = c[price_match.start(1):].strip()
            plan.append({"action": "open", "target": "amazon"})
            plan.append({"action": "search", "target": product})
            plan.append({"action": "click", "target": "Price: Low to High"})
            continue

        # "how much is X" / "how much does X cost"
        how_much_match = re.search(
            r"how much (?:is|does)\s+(.+?)(?:\s+cost)?$",
            cl,
        )
        if how_much_match:
            product = c[how_much_match.start(1):how_much_match.end(1)].strip()
            plan.append({"action": "open", "target": "amazon"})
            plan.append({"action": "search", "target": product})
            plan.append({"action": "click", "target": "Price: Low to High"})
            continue

        # type X as Y / type X value Y / type X is Y
        m = re.match(r"(?:type|enter)\s+(.+?)\s+(?:as|value|is)\s+(.+)", cl)
        if m:
            plan.append({
                "action": "type",
                "target": m.group(1).strip(),
                "value": m.group(2).strip(),
            })
            continue

        if cl.startswith("search "):
            plan.append({"action": "search", "target": c[7:].strip()})
            continue

        if cl.startswith(("find ", "get ", "show ")):
            # Generic fallback for "find X" / "get X" / "show X" that
            # weren't caught by the price/how-much patterns above.
            plan.append({"action": "open", "target": "amazon"})
            plan.append({"action": "search", "target": c.split(" ", 1)[1].strip()})
            continue

        if cl.startswith("click "):
            target = re.sub(r"^click(\s+on)?\s+", "", c, flags=re.IGNORECASE)
            plan.append({"action": "click", "target": target.strip()})
            continue

        if cl.startswith("press "):
            plan.append({"action": "press", "target": c[6:].strip()})
            continue

        if "scroll up" in cl:
            plan.append({"action": "scroll", "target": "up"})
            continue

        if "scroll down" in cl:
            plan.append({"action": "scroll", "target": "down"})
            continue

        if "screenshot" in cl:
            plan.append({"action": "screenshot"})
            continue

        if "refresh" in cl or "reload" in cl:
            plan.append({"action": "refresh"})
            continue

        if "go back" in cl:
            plan.append({"action": "back"})
            continue

        if "read page" in cl or "read the page" in cl:
            plan.append({"action": "read"})
            continue

        if "current url" in cl:
            plan.append({"action": "url"})
            continue

    return plan


def _normalize_plan(prompt, plan):
    if not plan:
        return plan

    lower_prompt = prompt.lower()

    if "youtube" not in lower_prompt:
        return plan

    youtube_target = _youtube_play_target(prompt)

    if not youtube_target:
        return plan

    normalized = []

    for step in plan:
        if step.get("action") == "click" and step.get("target", "").strip().lower() in {
            "play",
            "first song",
            "first video",
            "first result",
            "first search result",
        }:
            normalized.append({"action": "click", "target": f"{youtube_target} video"})
        else:
            normalized.append(step)

    if not any(
        step.get("action") == "click" and youtube_target in step.get("target", "").lower()
        for step in normalized
    ):
        normalized.append({"action": "click", "target": f"{youtube_target} video"})

    return normalized


def create_plan(prompt):

    raw = None

    lesson_text = learning.format_lessons_for_prompt(prompt)

    # ---- Attempt 1: ask the LLM ----

    try:
        result = ask_llm(SYSTEM_PROMPT + lesson_text + "\n\nUser:\n" + prompt)
        raw = result["response"]

        plan = _extract_json_array(raw)

        if plan:
            return _normalize_plan(prompt, plan)

    except Exception as e:
        print("Planner LLM call failed:", e)

    # ---- Attempt 2: ask the model to repair its own bad output ----
    # (only makes sense if we actually got some raw output back)

    if raw:
        try:
            repair = ask_llm(
                REPAIR_PROMPT.format(
                    bad_output=raw[:500],
                    schema=SYSTEM_PROMPT + lesson_text,
                    prompt=prompt,
                )
            )
            plan = _extract_json_array(repair["response"])

            if plan:
                return _normalize_plan(prompt, plan)

        except Exception as e:
            print("Planner repair attempt failed:", e)

    # ---- Attempt 3: rule-based fallback, guaranteed not to raise ----
    # Runs even if the LLM was completely unreachable.

    plan = _heuristic_plan(prompt)

    if plan:
        print("Planner: used heuristic fallback plan")
        return _normalize_plan(prompt, plan)

    error_msg = f"Could not produce a plan (last raw output: {raw[:200] if raw else None!r})"

    learning.log_mistake(prompt, None, error_msg)

    raise ValueError(f"{error_msg} for prompt: {prompt!r}")