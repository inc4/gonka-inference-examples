#!/usr/bin/env python3
"""
Gonka Inference — send requests to the Gonka network via gonka-openai SDK.

Usage:
    python send_inference_openai.py --privkey <hex> --address gonka1... --prompt "Hello!"
    python send_inference_openai.py --count 10 --delay 2

Environment variables:
    GONKA_PRIVATE_KEY   Private key in hex (alternative to --privkey)
    GONKA_ADDRESS       Account address gonka1... (alternative to --address)
    GONKA_NODE          API node URL (alternative to --node)
"""

from __future__ import annotations

import argparse
import logging
import os
import random
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from gonka_openai import Endpoint, GonkaOpenAI

# ──────────────────────────────────────────────────────────────────────────────
# Constants
# ──────────────────────────────────────────────────────────────────────────────

DEFAULT_NODE = "http://node2.gonka.ai:8000"
DEFAULT_MODEL = "Qwen/Qwen3-235B-A22B-Instruct-2507-FP8"
DEFAULT_MAX_TOKENS = 256

NODE_TA: dict[str, str] = {
    "http://node1.gonka.ai:8000": "gonka1y2a9p56kv044327uycmqdexl7zs82fs5ryv5le",
    "http://node2.gonka.ai:8000": "gonka1dkl4mah5erqggvhqkpc8j3qs5tyuetgdy552cp",
}

_QUESTIONS_FILE = Path(__file__).parent.parent / "questions.txt"
QUESTIONS: list[str] = [
    line for line in _QUESTIONS_FILE.read_text(encoding="utf-8").splitlines() if line.strip()
]

log = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Config
# ──────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Config:
    privkey: str
    address: str
    node: str
    transfer_address: str
    model: str
    max_tokens: int
    label: str
    count: int
    delay: float
    prompt: str | None


# ──────────────────────────────────────────────────────────────────────────────
# Runner
# ──────────────────────────────────────────────────────────────────────────────


def _run(config: Config) -> None:
    print(f"Node           : {config.node}")
    print(f"Transfer Agent : {config.transfer_address}")
    print(f"Model          : {config.model}")
    print(f"Label          : {config.label}")
    print(f"Requests       : {config.count}")
    print()

    node_url = config.node.rstrip("/") + "/v1"
    client = GonkaOpenAI(
        gonka_private_key=config.privkey,
        gonka_address=config.address,
        endpoints=[Endpoint(url=node_url, address=config.transfer_address)],
    )

    for i in range(config.count):
        prompt = f"[{config.label}#{i + 1}] {config.prompt or random.choice(QUESTIONS)}"

        print(f"--- Request {i + 1}/{config.count} ---")
        print(f"Prompt: {prompt}")

        try:
            response = client.chat.completions.create(
                model=config.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=config.max_tokens,
            )
            print(f"Inference ID : {response.id}")
            answer = response.choices[0].message.content if response.choices else ""
            print(f"Answer       : {answer}")
        except Exception as e:
            print(f"Error        : {e}")

        if i < config.count - 1:
            print()
            if config.delay > 0:
                time.sleep(config.delay)


# ──────────────────────────────────────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────────────────────────────────────


def _parse_args() -> Config:
    parser = argparse.ArgumentParser(
        description="Gonka inference — gonka-openai SDK client",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--privkey", default=os.environ.get("GONKA_PRIVATE_KEY"),
                        metavar="HEX", help="secp256k1 private key in hex (env: GONKA_PRIVATE_KEY)")
    parser.add_argument("--address", default=os.environ.get("GONKA_ADDRESS"),
                        metavar="ADDR", help="account address gonka1... (env: GONKA_ADDRESS)")
    parser.add_argument("--node", default=os.environ.get("GONKA_NODE", DEFAULT_NODE),
                        metavar="URL", help="API node URL (env: GONKA_NODE)")
    parser.add_argument("--transfer-address", default=None,
                        metavar="ADDR", help="Transfer Agent address (auto-detected from --node if omitted)")
    parser.add_argument("--model", default=DEFAULT_MODEL,
                        metavar="ID", help="model ID")
    parser.add_argument("--prompt", default=None,
                        metavar="TEXT", help="prompt text (random question used if omitted)")
    parser.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS,
                        metavar="N", help="max tokens in response")
    parser.add_argument("--label", default=None,
                        metavar="STR", help="tracking label for logs (random 6-char ID if omitted)")
    parser.add_argument("--count", type=int, default=1,
                        metavar="N", help="number of requests (cannot be used together with --prompt)")
    parser.add_argument("--delay", type=float, default=5.0,
                        metavar="SEC", help="delay between requests in seconds")

    args = parser.parse_args()

    if not args.privkey:
        parser.error("provide --privkey or set GONKA_PRIVATE_KEY")
    if not args.address:
        parser.error("provide --address or set GONKA_ADDRESS")
    if args.prompt and args.count != 1:
        parser.error("--count cannot be used together with --prompt")
    if args.count < 1:
        parser.error("--count must be >= 1")

    transfer_address = args.transfer_address or NODE_TA.get(args.node.rstrip("/"))
    if not transfer_address:
        parser.error(f"unknown node '{args.node}' — provide --transfer-address manually")

    return Config(
        privkey=args.privkey,
        address=args.address,
        node=args.node,
        transfer_address=transfer_address,
        model=args.model,
        max_tokens=args.max_tokens,
        label=args.label or uuid.uuid4().hex[:6],
        count=args.count,
        delay=args.delay,
        prompt=args.prompt,
    )


def main() -> None:
    logging.basicConfig(format="%(message)s", level=logging.WARNING)
    config = _parse_args()
    _run(config)


if __name__ == "__main__":
    main()
