#!/usr/bin/env python3
"""
Gonka Inference — send requests to the Gonka network via raw HTTP.

Usage:
    python send_inference.py --privkey <hex> --address gonka1... --prompt "Hello!"
    python send_inference.py --count 10 --delay 2

Environment variables:
    GONKA_PRIVATE_KEY   Private key in hex (alternative to --privkey)
    GONKA_ADDRESS       Account address gonka1... (alternative to --address)
    GONKA_NODE          API node URL (alternative to --node)
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import logging
import os
import random
import sys
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests
from ecdsa import SECP256k1, SigningKey

# ──────────────────────────────────────────────────────────────────────────────
# Constants
# ──────────────────────────────────────────────────────────────────────────────

SECP256K1_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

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
# Crypto
# ──────────────────────────────────────────────────────────────────────────────

def _sign(body_bytes: bytes, timestamp_ns: int, transfer_address: str, privkey_hex: str) -> str:
    """Sign a request body using Gonka signature scheme.

    Signature format:
        msg = sha256_hex(body) + str(timestamp_ns) + transfer_address
        sig = ECDSA_secp256k1(SHA256(msg)), compact r||s, low-S normalized, base64
    """
    payload_hash = hashlib.sha256(body_bytes).hexdigest()
    msg = (payload_hash + str(timestamp_ns) + transfer_address).encode()

    raw_key = privkey_hex.removeprefix("0x")
    sk = SigningKey.from_string(bytes.fromhex(raw_key), curve=SECP256k1)
    sig = sk.sign_deterministic(msg, hashfunc=hashlib.sha256)

    r, s = sig[:32], sig[32:]
    s_int = int.from_bytes(s, "big")
    if s_int > SECP256K1_ORDER // 2:
        s = (SECP256K1_ORDER - s_int).to_bytes(32, "big")

    return base64.b64encode(r + s).decode()

# ──────────────────────────────────────────────────────────────────────────────
# HTTP
# ──────────────────────────────────────────────────────────────────────────────

def _send(config: Config, prompt: str) -> dict[str, Any]:
    """Build, sign and send a single inference request."""
    body: dict[str, Any] = {
        "model": config.model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": config.max_tokens,
    }
    body_bytes = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode()
    timestamp_ns = time.time_ns()
    signature = _sign(body_bytes, timestamp_ns, config.transfer_address, config.privkey)

    headers = {
        "Content-Type": "application/json",
        "Authorization": signature,
        "X-Timestamp": str(timestamp_ns),
        "X-Requester-Address": config.address,
        "X-Transfer-Address": config.transfer_address,
    }

    resp = requests.post(
        f"{config.node.rstrip('/')}/v1/chat/completions",
        data=body_bytes,
        headers=headers,
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()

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

    for i in range(config.count):
        prompt = f"[{config.label}#{i + 1}] {config.prompt or random.choice(QUESTIONS)}"

        print(f"--- Request {i + 1}/{config.count} ---")
        print(f"Prompt: {prompt}")

        try:
            result = _send(config, prompt)
            print(f"Inference ID : {result.get('id', '?')}")
            choices = result.get("choices", [])
            answer = choices[0].get("message", {}).get("content", "") if choices else json.dumps(result, ensure_ascii=False)
            print(f"Answer       : {answer}")
        except requests.HTTPError as e:
            print(f"HTTP error   : {e.response.status_code} {e.response.text[:200]}")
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
        description="Gonka inference — raw HTTP client",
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
