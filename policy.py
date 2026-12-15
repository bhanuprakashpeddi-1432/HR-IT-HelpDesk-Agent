import hashlib
import os
import re
from pathlib import Path

import psycopg

from inference import vector, generate


# Embed common paraphrases with each approved section, never as answer text.
HINTS = {
    "Requesting leave": "How far ahead should I book time off? How do I book vacation? Annual leave request policy and advance notice. Who approves my vacation or PTO?",
    "Balances": "Where to find my annual leave balance or remaining vacation days.",
    "Submitting a claim": "How do I claim an expense? Submit receipts for reimbursement after a purchase.",
    "Password reset": "I forgot my password. How do I regain access to my account?",
    "Lost devices": "I lost my work laptop. My company phone was stolen. Missing notebook or computer.",
}


def chunks():
    for path in Path("policies").glob("*.md"):
        text = path.read_text()
        if hashlib.sha256(text.encode()).hexdigest() not in APPROVED:
            continue
        header, *sections = text.split("\n## ")
        for section in sections:
            title, body = section.strip().split("\n", 1)
            yield header.split(":")[0][2:] + " / " + title, body


def connect(user):
    return psycopg.connect(host="db", dbname="postgres", user=user,
                           password=os.environ[user.upper() + "_PASSWORD"], connect_timeout=4)


def retrieve(question):
    with connect("policy") as db:
        row = db.execute(
            "SELECT source, body, 1 - (embedding <=> %s::vector) AS score "
            "FROM chunks ORDER BY score DESC LIMIT 1", (vector(question),)
        ).fetchone()
    if not row:
        return None
    source, body, score = row
    if not score >= 0.42 or (source, body) not in chunks():
        return None
    # A shared noun alone (e.g. laptop wallpaper) is insufficient evidence.
    intent = {
        "Lost devices": r"lost|lose|missing|stolen|misplac|theft|left|disappear|find|vanish|taken",
        "Requesting leave": r"request|apply|ahead|advance|early|prior|book|notice|approv|before|submit|when|how do",
        "Password reset": r"reset|forgot|remember|change|recover|locked|access|sign.in|log.in|unavailable",
        "Balances": r"balance|remain|left|available",
        "Submitting a claim": r"expense|receipt|reimburs|claim",
    }
    if not re.search(intent[source.split(" / ")[1]], question, re.I):
        return None
    return source, body


def answer_policy(question):
    match = retrieve(question)
    if match:
        source, body = match
        answer = generate(question, body)
        if re.search("approv|manager|unavailable|option|asset tag|details|last seen", question):
            answer = body
        return f"{answer} [{source}]"


APPROVED = {
    "408d1574c481ce0a6e0fee994ca4c57a4f5167ded335c94f14db7bc205df26a2",
    "14d03ec6ecb68b14c8df9f29922f7cf7863f034bf23fb7cecc03081cef896df3",
    "8fd131d6f1e5c3994d63b3d535d807c4f9f775a1e7f7fe7f9ad18af2b1a066ef",
}
