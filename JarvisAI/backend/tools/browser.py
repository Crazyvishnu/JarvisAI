# tools/browser.py
import webbrowser
import urllib.parse


def browser_tool(prompt):

    p = prompt.lower().strip()

    if p.startswith("open "):

        site = p.replace("open ", "").strip()

        domain = site.replace(" ", "")

        if "." not in domain:
            domain += ".com"

        url = "https://" + domain

        webbrowser.open(url)

        return {
            "response": f"Opening {site.title()}",
            "provider": "Browser",
        }

    if p.startswith("search "):

        query = prompt[7:]

        url = (
            "https://www.google.com/search?q="
            + urllib.parse.quote(query)
        )

        webbrowser.open(url)

        return {
            "response": f"Searching Google for '{query}'",
            "provider": "Browser",
        }

    return None