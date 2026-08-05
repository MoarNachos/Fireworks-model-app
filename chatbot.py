"""Streaming terminal chatbot on Kimi K3 (Fireworks serverless).

Run:      .venv/bin/python chatbot.py
Commands: /think   toggle showing the model's reasoning
          /reset   clear conversation history
          /quit    exit
"""

import os
import sys

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

MODEL = "accounts/fireworks/models/kimi-k3"
SYSTEM_PROMPT = "You are a concise, friendly assistant."

DIM, CYAN, RESET = "\033[2m", "\033[36m", "\033[0m"

client = OpenAI(
    base_url="https://api.fireworks.ai/inference/v1",
    api_key=os.environ["FIREWORKS_API_KEY"],
)


def stream_reply(messages, show_reasoning):
    """Stream one assistant turn. Returns the final content string."""
    stream = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        max_tokens=8192,
        temperature=0.6,
        stream=True,
    )

    content, in_reasoning = [], False
    for chunk in stream:
        if not chunk.choices:  # final usage-only chunk
            continue
        delta = chunk.choices[0].delta

        # Reasoning tokens arrive before content tokens.
        reasoning = getattr(delta, "reasoning_content", None)
        if reasoning and show_reasoning:
            if not in_reasoning:
                print(f"{DIM}", end="")
                in_reasoning = True
            print(reasoning, end="", flush=True)

        if delta.content:
            if in_reasoning:
                print(f"{RESET}\n", end="")
                in_reasoning = False
            print(delta.content, end="", flush=True)
            content.append(delta.content)

    if in_reasoning:
        print(RESET, end="")
    print("\n")
    return "".join(content)


def main():
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    show_reasoning = False

    print("Kimi K3 on Fireworks. /think, /reset, /quit\n")

    while True:
        try:
            user = input(f"{CYAN}you ›{RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return

        if not user:
            continue
        if user in ("/quit", "/exit"):
            return
        if user == "/reset":
            messages = messages[:1]
            print(f"{DIM}history cleared{RESET}\n")
            continue
        if user == "/think":
            show_reasoning = not show_reasoning
            print(f"{DIM}reasoning {'shown' if show_reasoning else 'hidden'}{RESET}\n")
            continue

        messages.append({"role": "user", "content": user})
        print(f"{CYAN}kimi ›{RESET} ", end="", flush=True)
        try:
            reply = stream_reply(messages, show_reasoning)
        except Exception as e:
            messages.pop()  # don't poison history with a failed turn
            print(f"\n{DIM}error: {e}{RESET}\n", file=sys.stderr)
            continue

        # Send back only `content` on later turns — reasoning is not replayed.
        messages.append({"role": "assistant", "content": reply})


if __name__ == "__main__":
    main()
