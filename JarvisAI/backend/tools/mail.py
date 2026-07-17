import os
import re
import smtplib
from email.message import EmailMessage


def _response(message):
    return {
        "provider": "Mail",
        "response": message,
    }


def _parse_email_prompt(prompt):
    text = prompt.strip()

    patterns = [
        r"^(?:send\s+)?(?:gmail\s+)?(?:email|mail)\s+to\s+(?P<to>.+?)\s+subject\s+(?P<subject>.+?)\s+(?:body|message|saying|text)\s+(?P<body>.+)$",
        r"^(?:send\s+)?(?:gmail\s+)?(?:email|mail)\s+to\s+(?P<to>.+?)\s+(?:with\s+)?subject\s+(?P<subject>.+?)\s+(?:and\s+)?(?:body|message|saying|text)\s+(?P<body>.+)$",
        r"^(?:send\s+)?(?:gmail\s+)?(?:email|mail)\s+to\s+(?P<to>.+?)\s+(?:about|regarding|saying|message|body)\s+(?P<body>.+)$",
        r"^(?:send\s+)?(?:gmail\s+)?(?:email|mail)\s+(?P<to>.+?)\s+(?:about|regarding|saying|message|body)\s+(?P<body>.+)$",
        r"^(?:send\s+)?(?:gmail\s+)?(?:email|mail)\s+to\s+(?P<to>.+?)\s+(?:subject|title)\s+(?P<subject>.+)$",
    ]

    for pattern in patterns:
        match = re.match(pattern, text, flags=re.IGNORECASE | re.DOTALL)

        if match:
            subject = match.groupdict().get("subject") or "Jarvis message"
            body = match.groupdict().get("body") or ""

            return {
                "to": match.group("to").strip(),
                "subject": subject.strip(),
                "body": body.strip(),
            }

    return None


def email_tool(prompt):
    lowered = prompt.lower().strip()

    if not any(keyword in lowered for keyword in ("send email", "email to", "mail to", "send mail", "gmail")):
        return None

    details = _parse_email_prompt(prompt)

    if not details:
        return _response(
            "I could not parse the email request. Try: 'send email to someone@example.com subject Hello body Your text'."
        )

    smtp_host = os.getenv("MAIL_SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("MAIL_SMTP_PORT", "587"))
    sender = os.getenv("MAIL_ADDRESS", "")
    password = os.getenv("MAIL_APP_PASSWORD", "")
    sender_name = os.getenv("MAIL_SENDER_NAME", "Jarvis AI")

    if not sender or not password:
        return _response(
            "Mail is not configured yet. Set MAIL_ADDRESS and MAIL_APP_PASSWORD in your environment."
        )

    message = EmailMessage()
    message["From"] = f"{sender_name} <{sender}>"
    message["To"] = details["to"]
    message["Subject"] = details["subject"]
    message.set_content(details["body"])

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
            server.starttls()
            server.login(sender, password)
            server.send_message(message)

        return _response(
            f"Email sent to {details['to']} with subject '{details['subject']}'"
        )
    except Exception as e:
        return _response(str(e))
