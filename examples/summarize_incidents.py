"""Summarize synthetic, sanitized ServiceNow incidents with an LLM.

This example uses fabricated records only. Do not replace them with real
customer or employee incident data unless your organization has approved
the destination, retention, and data-processing arrangements.
"""
from __future__ import annotations

import json
import os

from dotenv import load_dotenv
from openai import OpenAI


SAMPLE_INCIDENTS = [
    {
        "number": "DEMO001",
        "short_description": "VPN access unavailable for remote staff",
        "description": "Several demo users cannot establish a VPN connection after a scheduled network change.",
        "priority": "2 - High",
        "state": "In Progress",
        "category": "Network",
    },
    {
        "number": "DEMO002",
        "short_description": "Internal reporting dashboard loads slowly",
        "description": "A fictional reporting dashboard takes longer than expected to load during peak usage.",
        "priority": "3 - Moderate",
        "state": "New",
        "category": "Software",
    },
    {
        "number": "DEMO003",
        "short_description": "Printer queue paused on a demo floor",
        "description": "A sample shared printer queue is paused and print jobs are waiting.",
        "priority": "4 - Low",
        "state": "Resolved",
        "category": "Hardware",
    },
]


ALLOWED_FIELDS = (
    "number",
    "short_description",
    "description",
    "priority",
    "state",
    "category",
)


def sanitize_incidents(records: list[dict]) -> list[dict]:
    """Allowlist fields and normalize values before preparing model input."""
    sanitized = []
    for record in records:
        clean = {}
        for field in ALLOWED_FIELDS:
            value = record.get(field, "")
            clean[field] = str(value)[:1000] if value is not None else ""
        sanitized.append(clean)
    return sanitized


def build_prompt(records: list[dict]) -> str:
    payload = json.dumps(sanitize_incidents(records), ensure_ascii=True, indent=2)
    return (
        "You are an IT service management analyst. Analyze only the synthetic "
        "incident records below. Do not infer personal identities. Provide: "
        "1) a brief operational summary, 2) recurring themes, 3) suggested "
        "next investigation steps, and 4) any limitations. Do not claim that "
        "a suggested action has been performed.\n\n"
        f"Synthetic incident records:\n{payload}"
    )


def main() -> None:
    load_dotenv()
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("Set OPENAI_API_KEY in your environment or .env file.")

    model = os.getenv("OPENAI_MODEL", "gpt-6.2-astra")
    client = OpenAI()
    response = client.responses.create(
        model=model,
        input=build_prompt(SAMPLE_INCIDENTS),
    )
    print(response.output_text)


if __name__ == "__main__":
    main()
