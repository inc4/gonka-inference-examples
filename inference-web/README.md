# Gonka Inference — Web UI

Browser-based chat interface for the Gonka network. Signing happens entirely in the browser — no backend required (except the optional CORS proxy).

---

## Quick Start

### 1. Start a local HTTP server

```bash
cd inference-web/

# Python (no dependencies)
python3 -m http.server 3333

# Or Node.js
npx serve -p 3333
```

Then open **http://localhost:3333** in your browser.

### 2. Start the CORS proxy

The Gonka nodes do not send CORS headers, so browsers block direct requests. The included proxy adds them:

```bash
node proxy.js
# Proxy starts on http://localhost:8080
```

The UI has `http://localhost:8080` pre-filled in **Settings → CORS Proxy** by default.

---

## Settings

Open **Settings** (gear icon, bottom-left) to configure the UI.

### Wallet — Connect Keplr

[Keplr](https://www.keplr.app/) is a Cosmos ecosystem browser wallet. If you have it installed:

1. Click **Connect Keplr** in Settings.
2. Keplr will ask you to approve adding the `gonka-mainnet` chain.
3. After approval your `gonka1...` address is filled in automatically.

> **Keplr not installed?** Paste your `gonka1...` address manually into the **Address** field.

### Private Key — why it is required

Keplr is a signing wallet: it signs Cosmos transactions and ADR-036 messages internally, but **never exposes the private key** — that is the core security model of browser wallets.

The Gonka inference protocol uses a custom signing scheme:

```
msg = sha256_hex(request_body) + timestamp_ns + transfer_agent_address
Authorization = base64( secp256k1_sign( sha256(msg), private_key ) )
```

This raw secp256k1 signature is **not** produced by Keplr's signing APIs (which wrap messages in Cosmos-specific formats). Therefore the private key must be provided directly so the browser can compute the correct signature.

**The key never leaves your browser.** Signing is done locally using [`@noble/curves`](https://github.com/paulmillr/noble-curves). You can verify this in DevTools → Network: the raw key is never sent anywhere.

#### How to export your private key

If your wallet was created with `inferenced`:

```bash
LD_LIBRARY_PATH=. ./inferenced keys export MY_WALLET \
    --keyring-backend test \
    --unarmored-hex \
    --unsafe
```

If your wallet was created in Keplr (with a 24-word mnemonic), import the mnemonic into `inferenced` first:

```bash
LD_LIBRARY_PATH=. ./inferenced keys add MY_WALLET \
    --keyring-backend test \
    --recover
# Enter your 24 words when prompted
# Then run the export command above
```

#### Key storage options

| Option | Behaviour |
|---|---|
| **Don't save** | Key is cleared when you navigate away |
| **Session** | Key is kept until the tab is closed |
| **Remember** | Key is stored in `localStorage` (survives browser restarts) |

Click **✕** next to the options to delete the stored key at any time.

### Node

| Field | Description |
|---|---|
| **API Node** | Gonka node to send requests to (`node1` or `node2`) |
| **Transfer Agent** | Auto-filled from the selected node; override only if needed |
| **CORS Proxy** | Local proxy address — keep `http://localhost:8080` unless you changed the port |
| **Max Tokens** | Maximum tokens in the model response |

### Model

Select the model from the dropdown. Currently one model is available on the network:

- `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8`

---

## Chat History

Conversations are saved automatically in **`localStorage`** under the key `gonka_convs`. They persist across browser restarts and are visible in the left sidebar grouped by date.

To view or clear them manually:

```
DevTools (F12) → Application → Local Storage → http://localhost:3333
```

---

## Available Nodes

| Node | URL | Transfer Agent |
|---|---|---|
| node1 | `http://node1.gonka.ai:8000` | `gonka1y2a9p56kv044327uycmqdexl7zs82fs5ryv5le` |
| node2 | `http://node2.gonka.ai:8000` | `gonka1dkl4mah5erqggvhqkpc8j3qs5tyuetgdy552cp` |

---

## One-Time Setup (new wallet)

If you do not have a Gonka wallet yet, follow the [One-Time Setup](../README.md#one-time-setup) in the parent README to create a wallet, fund it via the faucet, and register as a participant.
