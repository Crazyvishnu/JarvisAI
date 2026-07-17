import re

from browser.browser_agent import *


def _youtube_play_target(prompt):

    lowered = prompt.lower()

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
        mapping = {
            1: "first",
            2: "second",
            3: "third",
            4: "fourth",
            5: "fifth",
            6: "sixth",
            7: "seventh",
            8: "eighth",
            9: "ninth",
            10: "tenth",
        }
        return mapping.get(position, f"{position}th")

    return "first"


def _handle_youtube_sequence(prompt):

    lowered = prompt.lower()

    if "youtube" not in lowered:
        return None

    if "search" not in lowered or not re.search(r"\bplay\b|\bfirst song\b|\bfirst video\b|\bsecond song\b|\bsecond video\b", lowered):
        return None

    search_match = re.search(
        r"\bsearch\b\s*['\"“”]?(?P<query>.+?)(?:['\"“”]?[\s,;:.-]*)?(?=\s+(?:and|then)\s+play\b|\s+(?:and|then)\s+first\s+song\b|\s+(?:and|then)\s+first\s+video\b|\s+(?:and|then)\s+second\s+song\b|\s+(?:and|then)\s+second\s+video\b|$)",
        prompt,
        flags=re.IGNORECASE,
    )

    if not search_match:
        return None

    query = search_match.group("query").strip().strip("'\"“” ,;:.-")

    if not query:
        return None

    target = _youtube_play_target(prompt)

    open_url("youtube")
    search(query)
    click_text(f"{target} video")

    return {
        "provider": "Browser Agent",
        "response": f"Opened YouTube, searched '{query}', and played the {target} video",
    }

def browser_router(prompt):

    p = prompt.lower()

    youtube_sequence = _handle_youtube_sequence(prompt)

    if youtube_sequence:
        return youtube_sequence

    # ---------- Open ----------
    if p.startswith("open "):

        site = p.replace("open ", "").strip()

        return open_url(site)

    # ---------- Click ----------
    if p.startswith("click "):

        text = prompt[6:]

        return click_text(text)

    # ---------- Type ----------
    if p.startswith("type "):

        text = prompt[5:]

        return type_keyboard(text)

    # ---------- Enter ----------
    if "press enter" in p:

        return press_enter()

    # ---------- Scroll ----------
    if "scroll down" in p:

        return scroll_down()

    if "scroll up" in p:

        return scroll_up()

    # ---------- Screenshot ----------
    if "screenshot" in p:

        return screenshot()

    # ---------- Refresh ----------
    if "refresh" in p:

        return refresh()

    # ---------- Back ----------
    if "go back" in p:

        return go_back()

    # ---------- Read ----------
    if "read page" in p:

        return read_page()

    # ---------- URL ----------
    if "current url" in p:

        return current_url()

    return None