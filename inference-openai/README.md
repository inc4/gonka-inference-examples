# inference-openai

Send inference requests to the Gonka network via the `gonka-openai` SDK.
Fully compatible with the official OpenAI Python SDK interface.

> No wallet or not registered yet? → [One-Time Setup](../README.md#one-time-setup)

---

## Step 1: Install dependencies

```bash
python3 -m venv .venv
.venv/bin/pip install gonka-openai
```

---

## Step 2: Run the script

Make sure environment variables are set:

```bash
export GONKA_PRIVATE_KEY="YOUR_HEX_PRIVKEY"
export GONKA_ADDRESS="gonka1..."
```

### Single request with a prompt

```bash
.venv/bin/python3 send_inference_openai.py --prompt "What is 2+2?"
```

### Multiple random requests

```bash
.venv/bin/python3 send_inference_openai.py --count 10
```

### Specify a node manually

```bash
.venv/bin/python3 send_inference_openai.py \
    --node http://node1.gonka.ai:8000 \
    --prompt "What is 2+2?"
```

---

## All flags

| Flag | Default | Description |
|------|---------|-------------|
| `--privkey` | `$GONKA_PRIVATE_KEY` | Private key in hex |
| `--address` | `$GONKA_ADDRESS` | Account address `gonka1...` |
| `--node` | `http://node2.gonka.ai:8000` | API node URL |
| `--transfer-address` | auto-detected from `--node` | Transfer Agent address |
| `--model` | `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8` | Model ID |
| `--prompt` | random from 100 | Prompt text |
| `--max-tokens` | `256` | Max tokens in response |
| `--label` | random 6-char ID | Tracking label for logs |
| `--count` | `1` | Number of requests (cannot be used with `--prompt`) |
| `--delay` | `5` | Delay between requests (seconds) |
