import secrets
import subprocess
import time

from project_paths import PROJECT_ROOT

PENDING_COMMANDS = {}
COMMAND_TTL_SECONDS = 300
MAX_OUTPUT_CHARS = 12000

BLOCKED_FRAGMENTS = (
    "format ",
    "diskpart",
    "shutdown",
    "restart-computer",
    "remove-item -recurse",
    "del /s",
    "rmdir /s",
    "rd /s",
)


def _response(message):
    return {
        "provider": "Terminal",
        "response": message,
    }


def _cleanup():
    now = time.time()

    for command_id, action in list(PENDING_COMMANDS.items()):
        if now - action["created_at"] > COMMAND_TTL_SECONDS:
            PENDING_COMMANDS.pop(command_id, None)


def _extract_command(prompt):
    lowered = prompt.lower().strip()

    for prefix in ("run command ", "execute command ", "terminal ", "cmd "):
        if lowered.startswith(prefix):
            return prompt[len(prefix):].strip()

    return None


def _is_blocked(command):
    lowered = command.lower()
    return any(fragment in lowered for fragment in BLOCKED_FRAGMENTS)


def _request_confirmation(command):
    if _is_blocked(command):
        return _response("I blocked that command because it looks destructive.")

    command_id = secrets.token_hex(3)
    PENDING_COMMANDS[command_id] = {
        "command": command,
        "created_at": time.time(),
    }

    return _response(
        "Terminal command needs confirmation.\n\n"
        f"ID: {command_id}\n"
        f"Command: {command}\n\n"
        f"Reply with: confirm {command_id}"
    )


def _run_confirmed(command_id):
    _cleanup()
    action = PENDING_COMMANDS.pop(command_id, None)

    if not action:
        return _response("No pending command found for that confirmation ID.")

    completed = subprocess.run(
        ["powershell", "-NoProfile", "-Command", action["command"]],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )

    output = (completed.stdout or "") + (completed.stderr or "")

    if not output.strip():
        output = "(no output)"

    if len(output) > MAX_OUTPUT_CHARS:
        output = output[:MAX_OUTPUT_CHARS] + "\n\n[truncated]"

    return _response(
        f"Exit code: {completed.returncode}\n\n{output}"
    )


def terminal_tool(prompt):
    stripped = prompt.strip()
    lowered = stripped.lower()

    if lowered.startswith("confirm "):
        return _run_confirmed(stripped.split(None, 1)[1].strip())

    if lowered.startswith("cancel "):
        command_id = stripped.split(None, 1)[1].strip()
        PENDING_COMMANDS.pop(command_id, None)
        return _response(f"Cancelled {command_id}.")

    command = _extract_command(prompt)

    if command:
        return _request_confirmation(command)

    return None
