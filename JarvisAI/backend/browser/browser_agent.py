import asyncio
import re
import threading
from urllib.parse import quote_plus, urlparse

from playwright.async_api import async_playwright

playwright = None
browser = None
page = None
_browser_loop = None
_loop_ready = threading.Event()
_loop_lock = threading.Lock()
_run_lock = threading.Lock()

_ORDINAL_WORDS = {
    "first": 1,
    "1st": 1,
    "second": 2,
    "2nd": 2,
    "third": 3,
    "3rd": 3,
    "fourth": 4,
    "4th": 4,
    "fifth": 5,
    "5th": 5,
    "sixth": 6,
    "6th": 6,
    "seventh": 7,
    "7th": 7,
    "eighth": 8,
    "8th": 8,
    "ninth": 9,
    "9th": 9,
    "tenth": 10,
    "10th": 10,
}


async def _ensure_page_async():
    """Create or reuse the shared browser page inside the browser loop."""
    global playwright, browser, page

    try:
        if page is not None:
            await page.title()
            return page
    except Exception:
        pass

    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(headless=False)
    page = await browser.new_page()
    return page


def _browser_thread_main():
    global _browser_loop

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    _browser_loop = loop
    _loop_ready.set()
    loop.run_forever()


def _ensure_browser_loop():
    global _browser_loop

    if _browser_loop is not None:
        return

    with _loop_lock:
        if _browser_loop is None:
            thread = threading.Thread(target=_browser_thread_main, daemon=True)
            thread.start()
            _loop_ready.wait()


def run(fn, *args, **kwargs):
    """Run an async browser function on the shared browser loop."""
    _ensure_browser_loop()

    async def _call():
        p = await _ensure_page_async()
        return await fn(p, *args, **kwargs)

    with _run_lock:
        future = asyncio.run_coroutine_threadsafe(_call(), _browser_loop)
        return future.result()


def _response(message, provider="Browser Agent"):
    return {
        "provider": provider,
        "response": message,
    }


def _normalize_url(site):
    site = site.strip()

    if not site:
        return site

    parsed = urlparse(site)

    if parsed.scheme:
        return site

    if " " in site:
        return "https://www.google.com/search?q=" + quote_plus(site)

    if "." not in site:
        site = "www." + site + ".com"

    return "https://" + site


def _url_candidates(site):
    site = site.strip()

    if not site:
        return []

    parsed = urlparse(site)

    if parsed.scheme:
        return [site]

    if " " in site:
        return ["https://www.google.com/search?q=" + quote_plus(site)]

    candidates = []

    if "." in site:
        candidates.append("https://" + site)

        if not site.lower().startswith("www."):
            candidates.append("https://www." + site)
    else:
        candidates.append("https://www." + site + ".com")
        candidates.append("https://" + site + ".com")
        candidates.append("https://www.google.com/search?q=" + quote_plus(site))

    # Remove duplicates while preserving order.
    seen = set()
    deduped = []

    for candidate in candidates:
        if candidate not in seen:
            seen.add(candidate)
            deduped.append(candidate)

    return deduped


def _current_domain(page):
    try:
        return urlparse(page.url).netloc.lower()
    except Exception:
        return ""


def _is_youtube_page(page):
    domain = _current_domain(page)
    return "youtube.com" in domain or "youtu.be" in domain


def _ordinal_to_index(text):
    lowered = text.lower()

    for word, position in _ORDINAL_WORDS.items():
        if re.search(rf"\b{re.escape(word)}\b", lowered):
            return position - 1

    numeric_match = re.search(r"\b(\d+)(?:st|nd|rd|th)?\b", lowered)

    if numeric_match:
        position = int(numeric_match.group(1))

        if position > 0:
            return position - 1

    return 0


def _youtube_result_locator(page):
    return page.locator(
        "ytd-video-renderer a#video-title, "
        "ytd-rich-item-renderer a#video-title-link, "
        "ytd-grid-video-renderer a#video-title, "
        "a#video-title"
    )


def open_url(site):
    async def _open(page):
        candidates = _url_candidates(site)

        if not candidates:
            raise RuntimeError("No URL could be generated for an empty site input")

        errors = []

        for url in candidates:
            try:
                await page.goto(url, wait_until="domcontentloaded")
                return _response(f"Opened {url}")
            except Exception as exc:
                errors.append(f"{url}: {exc}")

        raise RuntimeError("Failed to open site. Attempts: " + " | ".join(errors[:3]))

    return run(_open)


def search(query):
    async def _search(page):
        if _is_youtube_page(page):
            url = "https://www.youtube.com/results?search_query=" + quote_plus(query.strip())
            await page.goto(url)
            await page.wait_for_load_state("domcontentloaded")

            return _response(f"Searched YouTube for '{query}'")

        url = "https://www.google.com/search?q=" + quote_plus(query.strip())
        await page.goto(url)
        return _response(f"Searched for '{query}'")

    return run(_search)


def click_text(text):
    async def _click(page):
        normalized = text.strip().lower()

        if _is_youtube_page(page):
            if normalized in {"search bar", "search", "youtube search bar"}:
                await page.locator("input#search, textarea#search, input[placeholder*='Search']").first.click()
                return _response("Focused YouTube search bar")

            if any(keyword in normalized for keyword in ("play", "video", "song", "result")):
                result_index = _ordinal_to_index(normalized)
                results = _youtube_result_locator(page)

                await page.wait_for_load_state("domcontentloaded")

                try:
                    await page.wait_for_selector(
                        "ytd-video-renderer a#video-title, ytd-rich-item-renderer a#video-title-link, ytd-grid-video-renderer a#video-title, a#video-title",
                        timeout=10000,
                    )
                except Exception:
                    pass

                result_count = await results.count()

                if result_count == 0:
                    raise RuntimeError("No YouTube results were found to click")

                if result_index >= result_count:
                    result_index = 0

                await results.nth(result_index).click(timeout=5000)
                return _response(f"Clicked '{text}'")

        locator = page.get_by_text(text, exact=False)
        await locator.first.click(timeout=5000)
        return _response(f"Clicked '{text}'")

    return run(_click)


def type_text(selector, text):
    async def _type(page):
        await page.locator(selector).fill(text)
        return _response(f"Typed into '{selector}'")

    return run(_type)


def _field_candidates(field_name):
    normalized = field_name.strip()

    if not normalized:
        return []

    lowered = normalized.lower()
    candidates = [
        f"input[name='{normalized}']",
        f"textarea[name='{normalized}']",
        f"input[id='{normalized}']",
        f"textarea[id='{normalized}']",
        f"input[placeholder*='{normalized}' i]",
        f"textarea[placeholder*='{normalized}' i]",
        f"input[aria-label*='{normalized}' i]",
        f"textarea[aria-label*='{normalized}' i]",
    ]

    aliases = {
        "username": ["username", "login", "user", "email", "login_field"],
        "user name": ["username", "login", "user", "email", "login_field"],
        "email": ["email", "username", "login", "login_field"],
        "password": ["password", "pass", "password_field"],
        "search": ["search", "q"],
    }

    for alias in aliases.get(lowered, []):
        candidates.extend([
            f"input[name='{alias}']",
            f"textarea[name='{alias}']",
            f"input[id='{alias}']",
            f"textarea[id='{alias}']",
            f"input[type='{alias}']",
            f"input[placeholder*='{alias}' i]",
            f"textarea[placeholder*='{alias}' i]",
            f"input[aria-label*='{alias}' i]",
            f"textarea[aria-label*='{alias}' i]",
        ])

    return candidates


def fill_field(field_name, text):
    async def _fill(page):
        normalized = field_name.strip()

        if not normalized:
            raise RuntimeError("Field name is empty")

        if any(ch in normalized for ch in "#.[ ]>"):
            try:
                await page.locator(normalized).first.fill(text, timeout=2500)
                return _response(f"Filled '{field_name}'")
            except Exception:
                pass

        for selector in _field_candidates(normalized):
            try:
                candidate = page.locator(selector).first
                await candidate.wait_for(state="visible", timeout=1500)
                await candidate.fill(text, timeout=1500)
                return _response(f"Filled '{field_name}'")
            except Exception:
                continue

        try:
            await page.get_by_label(normalized, exact=False).fill(text, timeout=2500)
            return _response(f"Filled '{field_name}'")
        except Exception:
            pass

        try:
            await page.get_by_placeholder(normalized, exact=False).fill(text, timeout=2500)
            return _response(f"Filled '{field_name}'")
        except Exception:
            pass

        role_aliases = {
            "username": ["username", "email", "login", "user name"],
            "password": ["password", "pass"],
            "search": ["search", "find", "query"],
        }

        for alias in role_aliases.get(normalized.lower(), []):
            try:
                await page.get_by_label(alias, exact=False).fill(text, timeout=2500)
                return _response(f"Filled '{field_name}'")
            except Exception:
                pass

        raise RuntimeError(f"Could not find a visible field matching '{field_name}'")

    return run(_fill)


def type_keyboard(text):
    async def _type(page):
        await page.keyboard.type(text)
        return _response(f"Typed '{text}'")

    return run(_type)


def press_key(key):
    async def _press(page):
        await page.keyboard.press(key)
        return _response(f"Pressed '{key}'")

    return run(_press)


def press_enter():
    return press_key("Enter")


def scroll_down():
    async def _scroll(page):
        await page.mouse.wheel(0, 900)
        return _response("Scrolled down")

    return run(_scroll)


def scroll_up():
    async def _scroll(page):
        await page.mouse.wheel(0, -900)
        return _response("Scrolled up")

    return run(_scroll)


def screenshot(path="browser_screenshot.png"):
    async def _shot(page):
        await page.screenshot(path=path, full_page=True)
        return _response(f"Screenshot saved to {path}")

    return run(_shot)


def refresh():
    async def _refresh(page):
        await page.reload()
        return _response("Page refreshed")

    return run(_refresh)


def go_back():
    async def _back(page):
        await page.go_back()
        return _response("Went back")

    return run(_back)


def read_page():
    async def _read(page):
        title = await page.title()
        return _response(f"Title: {title}")

    return run(_read)


def current_url():
    async def _url(page):
        return _response(page.url)

    return run(_url)


def start_browser():
    """Call this once at app startup to warm up the browser thread
    before any HTTP requests arrive."""
    return run(lambda p: p)
