import subprocess

APPS = {
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "cmd": "cmd.exe",
    "explorer": "explorer.exe",
    "file manager": "explorer.exe",
    "file explorer": "explorer.exe",
    "files app": "explorer.exe",
    "vscode": "code",
}


def open_app(prompt):
    p = prompt.lower()

    for app, path in APPS.items():
        if app in p:
            try:
                subprocess.Popen(path)

                return {
                    "response": f"Opening {app.title()}...",
                    "provider": "Apps"
                }

            except Exception as e:
                return {
                    "response": str(e),
                    "provider": "Apps"
                }

    return None