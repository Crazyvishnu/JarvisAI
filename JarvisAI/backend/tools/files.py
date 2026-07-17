import re
from pathlib import Path

from project_paths import PROJECT_ROOT, resolve_project_path

MAX_READ_CHARS = 12000

# Extension -> subfolder name used by the "organize" command.
CATEGORY_BY_EXTENSION = {
    ".png": "images", ".jpg": "images", ".jpeg": "images", ".gif": "images",
    ".webp": "images", ".svg": "images", ".bmp": "images",
    ".pdf": "documents", ".doc": "documents", ".docx": "documents",
    ".txt": "documents", ".md": "documents", ".xlsx": "documents", ".csv": "documents",
    ".py": "code", ".js": "code", ".jsx": "code", ".ts": "code", ".tsx": "code",
    ".java": "code", ".cpp": "code", ".c": "code", ".html": "code", ".css": "code",
    ".zip": "archives", ".rar": "archives", ".7z": "archives", ".tar": "archives", ".gz": "archives",
    ".mp3": "audio", ".wav": "audio", ".flac": "audio",
    ".mp4": "video", ".mov": "video", ".mkv": "video",
}
DEFAULT_CATEGORY = "misc"

# Files an "organize" pass should never move.
ORGANIZE_IGNORE = {"jarvis.db", ".env", ".gitignore"}


def _response(message):
    return {
        "provider": "Files",
        "response": message,
    }


def _relative(path):
    return str(path.relative_to(PROJECT_ROOT))


def _looks_like_local_search(prompt):
    lowered = prompt.lower()

    local_markers = (
        "local",
        "project",
        "codebase",
        "backend",
        "frontend",
        "memory",
        "file",
        "files",
        "code",
    )

    web_markers = (
        "youtube",
        "google",
        "amazon",
        "flipkart",
        "github",
        "website",
        "web",
    )

    if any(marker in lowered for marker in web_markers):
        return False

    return any(marker in lowered for marker in local_markers)


def _extract_search_term(prompt):
    stripped = prompt.strip()

    patterns = (
        r"^(?:find|search)\s+(?:for\s+)?(?P<query>.+?)(?:\s+in\s+(?:the\s+)?(?:local\s+)?(?:project|codebase|backend|frontend|files?|code))?$",
        r"^(?:find|search)\s+(?:in\s+(?:the\s+)?(?:local\s+)?(?:project|codebase|backend|frontend|files?|code)\s+)?(?P<query>.+)$",
        r"^(?:show me|look up)\s+(?P<query>.+?)\s+(?:in\s+(?:the\s+)?(?:local\s+)?(?:project|codebase|backend|frontend|files?|code))$",
    )

    for pattern in patterns:
        match = re.match(pattern, stripped, flags=re.IGNORECASE | re.DOTALL)

        if match:
            query = match.group("query").strip().strip('"\'“” ,;:.-')

            if query:
                return query

    return None


def _search_project(prompt):
    query = _extract_search_term(prompt)

    if not query:
        return None

    query_lower = query.lower()
    hits = []

    for path in PROJECT_ROOT.rglob("*"):
        if not path.is_file():
            continue

        if path.name in {".git", "jarvis.db"}:
            continue

        if any(part.lower() in {".git", "venv", ".venv", "node_modules", "dist", "__pycache__"} for part in path.parts):
            continue

        rel = _relative(path)

        if query_lower in path.name.lower() or query_lower in rel.lower():
            hits.append(rel)
            continue

        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue

        if query_lower in text.lower():
            hits.append(rel)

        if len(hits) >= 50:
            break

    if not hits:
        return _response(f'No local matches found for "{query}".')

    return _response("Local matches for \"{}\":\n{}".format(query, "\n".join(f"- {item}" for item in hits)))


def _extract_path(prompt, verbs):
    verbs = sorted(verbs, key=len, reverse=True)
    pattern = rf"^(?:{'|'.join(verbs)})\s+(?:file\s+)?(?P<path>.+)$"
    match = re.match(pattern, prompt.strip(), flags=re.IGNORECASE)

    if not match:
        return None

    return match.group("path").strip()


def _split_write_request(prompt):
    stripped = prompt.strip()

    match = re.match(
        r"^(?:write|create|overwrite)\s+(?:file\s+)?(?P<path>.+?)\s+(?:with|content:)\s*(?P<content>.+)$",
        stripped,
        flags=re.IGNORECASE | re.DOTALL,
    )

    if match:
        return match.group("path").strip(), match.group("content")

    match = re.match(
        r"^(?:write|create|overwrite)\s+(?:file\s+)?(?P<path>.+)$",
        stripped,
        flags=re.IGNORECASE | re.DOTALL,
    )

    if match:
        return match.group("path").strip(), ""

    match = re.match(
        r"^(?:append)\s+(?:to\s+)?(?:file\s+)?(?P<path>.+?)\s+(?:with|content:)\s*(?P<content>.+)$",
        stripped,
        flags=re.IGNORECASE | re.DOTALL,
    )

    if match:
        return match.group("path").strip(), match.group("content")

    match = re.match(
        r"^(?:append)\s+(?:to\s+)?(?:file\s+)?(?P<path>.+)$",
        stripped,
        flags=re.IGNORECASE | re.DOTALL,
    )

    if match:
        return match.group("path").strip(), ""

    return None, None


def _normalize_write_path(raw_path):
    cleaned = raw_path.strip().strip('"').strip("'")

    if not cleaned:
        return cleaned

    if any(sep in cleaned for sep in ("/", "\\")):
        return cleaned

    if cleaned.lower().startswith(("backend", "frontend", "memory", "voice")):
        return cleaned

    return str(Path("backend") / cleaned)


def _list_files(prompt):
    raw_path = _extract_path(prompt, ["list", "show files in", "list files in"])

    if raw_path is None:
        return None

    if raw_path.lower() in {"files", "project files"}:
        raw_path = "."

    try:
        path = resolve_project_path(raw_path)

        if not path.exists():
            return _response(f"{_relative(path)} does not exist.")

        if path.is_file():
            return _response(_relative(path))

        items = []

        for child in sorted(path.iterdir(), key=lambda p: (p.is_file(), p.name.lower())):
            if child.name in {".git", "venv", "node_modules", "dist", "__pycache__"}:
                continue
            suffix = "/" if child.is_dir() else ""
            items.append(_relative(child) + suffix)

        return _response("\n".join(items[:200]) or "No files found.")
    except Exception as e:
        return _response(str(e))


def _read_file(prompt):
    raw_path = _extract_path(prompt, ["read", "open", "show"])

    if raw_path is None:
        return None

    # A bare word with no extension and no path separator (e.g. "manager",
    # from "open file manager") almost never refers to a real project file —
    # it's usually meant for another tool (like opening an app). Only treat
    # it as a file-read request if it looks like a path, or it actually
    # resolves to something that exists.
    looks_like_a_path = any(marker in raw_path for marker in (".", "/", "\\"))

    try:
        path = resolve_project_path(raw_path)
    except Exception as e:
        if looks_like_a_path:
            return _response(str(e))
        return None

    if not path.exists():
        if not looks_like_a_path:
            return None
        return _response(f"{_relative(path)} does not exist.")

    if not path.is_file():
        return _response(f"{_relative(path)} is a folder. Ask me to list it.")

    text = path.read_text(encoding="utf-8", errors="replace")

    if len(text) > MAX_READ_CHARS:
        text = text[:MAX_READ_CHARS] + "\n\n[truncated]"

    return _response(f"{_relative(path)}:\n\n{text}")


def _write_file(prompt):
    raw_path, content = _split_write_request(prompt)

    if not raw_path:
        return None

    append = prompt.strip().lower().startswith("append")

    try:
        path = resolve_project_path(_normalize_write_path(raw_path))
        path.parent.mkdir(parents=True, exist_ok=True)

        if content is None:
            content = ""

        if append:
            with path.open("a", encoding="utf-8") as f:
                f.write(content)
            action = "Appended to"
        else:
            path.write_text(content, encoding="utf-8")
            action = "Wrote"

        return _response(f"{action} {_relative(path)}")
    except Exception as e:
        return _response(str(e))


def _make_folder(prompt):
    match = re.match(
        r"^(?:create|make|new)\s+folder\s+(?P<path>.+)$",
        prompt.strip(),
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    raw_path = match.group("path").strip().strip('"\'')

    if not raw_path:
        return _response("Tell me what to name the folder, e.g. 'create folder notes/ideas'.")

    try:
        folder = resolve_project_path(raw_path)
        folder.mkdir(parents=True, exist_ok=True)
        return _response(f"Created folder {_relative(folder)}")
    except Exception as e:
        return _response(str(e))


def _move_or_rename(prompt):
    match = re.match(
        r"^(?:move|rename)\s+(?:file\s+)?(?P<src>.+?)\s+to\s+(?P<dest>.+)$",
        prompt.strip(),
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    raw_src = match.group("src").strip().strip('"\'')
    raw_dest = match.group("dest").strip().strip('"\'')

    try:
        src = resolve_project_path(raw_src)

        if not src.exists():
            return _response(f"{raw_src} does not exist.")

        if raw_dest.endswith(("/", "\\")):
            dest_dir = resolve_project_path(raw_dest.rstrip("/\\"))
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / src.name
        else:
            dest = resolve_project_path(raw_dest)

            if dest.exists() and dest.is_dir():
                dest = dest / src.name
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)

        src.rename(dest)

        return _response(f"Moved {_relative(src)} -> {_relative(dest)}")
    except Exception as e:
        return _response(str(e))


def _organize_folder(prompt):
    match = re.match(
        r"^(?:organize|organise)\s+(?:the\s+)?(?:folder\s+)?(?P<path>.*)$",
        prompt.strip(),
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    raw_path = match.group("path").strip().strip('"\'')

    if raw_path.lower() in {"", "files", "project", "project files", "my files"}:
        raw_path = "."

    try:
        folder = resolve_project_path(raw_path)
    except Exception as e:
        return _response(str(e))

    if not folder.exists() or not folder.is_dir():
        return _response(f"{raw_path} is not a folder I can organize.")

    moved = []

    for item in sorted(folder.iterdir()):
        if item.is_dir():
            continue

        if item.name in ORGANIZE_IGNORE:
            continue

        category = CATEGORY_BY_EXTENSION.get(item.suffix.lower(), DEFAULT_CATEGORY)
        target_dir = folder / category
        target_dir.mkdir(exist_ok=True)

        destination = target_dir / item.name

        if destination.exists():
            continue

        item.rename(destination)
        moved.append(f"{item.name} -> {category}/")

    if not moved:
        return _response(f"Nothing loose to organize in {_relative(folder)} — it's already tidy.")

    return _response(
        "Organized {}:\n{}".format(_relative(folder), "\n".join(f"- {m}" for m in moved))
    )


def file_tool(prompt):
    p = prompt.strip().lower()

    if _looks_like_local_search(prompt) and p.startswith(("find ", "search ", "look up ", "show me ")):
        result = _search_project(prompt)

        if result:
            return result

    if p.startswith(("organize ", "organise ", "organize", "organise")):
        result = _organize_folder(prompt)

        if result:
            return result

    if p.startswith(("create folder ", "make folder ", "new folder ")):
        result = _make_folder(prompt)

        if result:
            return result

    if p.startswith("move ") or p.startswith("rename "):
        result = _move_or_rename(prompt)

        if result:
            return result

    if p.startswith(("list ", "show files in", "list files in")):
        return _list_files(prompt)

    if p.startswith(("read ", "open file ", "show file ")):
        return _read_file(prompt)

    if p.startswith(("write ", "create ", "overwrite ", "append ")):
        return _write_file(prompt)

    return None