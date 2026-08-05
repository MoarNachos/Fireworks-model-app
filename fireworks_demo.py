"""Kimi K3 on Fireworks serverless, via the OpenAI-compatible API.

Run:  .venv/bin/python fireworks_demo.py
"""

import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

MODEL = "accounts/fireworks/models/kimi-k3"

client = OpenAI(
    base_url="https://api.fireworks.ai/inference/v1",
    api_key=os.environ["FIREWORKS_API_KEY"],
)


def basic():
    resp = client.chat.completions.create(
        model=MODEL,
        max_tokens=4096,
        messages=[{"role": "user", "content": "In two sentences: what is Kimi K3?"}],
    )
    msg = resp.choices[0].message
    # K3 is a reasoning model: chain-of-thought lands in reasoning_content,
    # the actual answer in content. Budget max_tokens for both.
    if msg.reasoning_content:
        print(f"[thinking: {len(msg.reasoning_content)} chars, hidden]\n")
    print(msg.content)
    print(f"\n[tokens: {resp.usage.prompt_tokens} in / {resp.usage.completion_tokens} out]")


def streaming():
    stream = client.chat.completions.create(
        model=MODEL,
        max_tokens=4096,
        stream=True,
        messages=[{"role": "user", "content": "Count from 1 to 10, one per line."}],
    )
    for chunk in stream:
        # the final usage chunk has an empty choices list
        if not chunk.choices:
            continue
        if delta := chunk.choices[0].delta.content:
            print(delta, end="", flush=True)
    print()


def vision():
    """K3 accepts image_url inputs alongside text."""
    resp = client.chat.completions.create(
        model=MODEL,
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Describe this image in one sentence."},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": "https://images.unsplash.com/photo-1582538885592-e70a5d7ab3d3?auto=format&fit=crop&w=1024&q=80"
                        },
                    },
                ],
            }
        ],
    )
    print(resp.choices[0].message.content)


if __name__ == "__main__":
    for name, fn in [("basic", basic), ("streaming", streaming), ("vision", vision)]:
        print(f"\n{'=' * 60}\n{name}\n{'=' * 60}")
        fn()
