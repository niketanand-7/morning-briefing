# src/sender.py
import requests
from src.config import DISCORD_WEBHOOK_URL

DISCORD_MAX_LEN = 2000


def split_message(text):
    if len(text) <= DISCORD_MAX_LEN:
        return [text]
    chunks = []
    current = ""
    for line in text.split("\n"):
        if len(current) + len(line) + 1 > DISCORD_MAX_LEN:
            if current:
                chunks.append(current)
            current = line
        else:
            current = current + "\n" + line if current else line
    if current:
        chunks.append(current)
    return chunks


def send_webhook(message):
    chunks = split_message(message)
    for chunk in chunks:
        response = requests.post(
            DISCORD_WEBHOOK_URL,
            json={"content": chunk},
            timeout=10,
        )
        response.raise_for_status()
