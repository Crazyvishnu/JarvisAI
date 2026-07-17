from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DENIED_PARTS = {
    ".git",
    ".env",
    ".env.local",
    "venv",
    ".venv",
    "node_modules",
    "dist",
    "__pycache__",
}


def resolve_project_path(raw_path):
    cleaned = raw_path.strip().strip('"').strip("'")

    if not cleaned:
        raise ValueError("Path is empty")

    path = (PROJECT_ROOT / cleaned).resolve()

    if path != PROJECT_ROOT and PROJECT_ROOT not in path.parents:
        raise ValueError("Path must stay inside the Jarvis project")

    lowered_parts = {part.lower() for part in path.relative_to(PROJECT_ROOT).parts}

    if lowered_parts & DENIED_PARTS:
        raise ValueError("That path is protected")

    return path
