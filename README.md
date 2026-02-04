# ⚡ Crypto-Native AI Agent

An AI agent that holds its own Bitcoin funds using **Cashu** (Chaumian e-cash on Lightning Network).

🎬 **[Watch Demo Video](https://youtu.be/bJ_QwsnB3HI)** | 🌐 **[Project Website](https://pedrosuffert.github.io/cde-report/index.html)**

## 🧠 What is this?

This project implements a conversational AI agent that:
- **Holds its own keys** — Uses BIP32/BIP39 for deterministic key derivation
- **Manages real Bitcoin** — Deposits and payments via Lightning Network
- **Preserves privacy** — Cashu blind signatures make transactions unlinkable

```
User: "Deposit 100 sats"
Agent: [Generates Lightning invoice + QR code]
User: "I paid"
Agent: [Verifies payment, mints Cashu tokens] ✅ Received 100 sats!
```

---

## 🏗️ Architecture

```
├── main.py                 # Streamlit app entry point
├── config.py               # Environment settings (Pydantic)
└── src/
    ├── models/
    │   └── wallet.py       # Data models (WalletBalance, PaymentResult, DepositRequest)
    ├── services/
    │   ├── cashu_service.py    # Cashu wallet operations
    │   └── llm_service.py      # Groq LLM wrapper
    ├── agent/
    │   ├── core.py         # Agent conversation loop
    │   └── tools.py        # Tool definitions & execution
    └── ui/
        ├── state.py        # Streamlit session state
        └── components.py   # UI rendering (sidebar, chat)
```

### Key Design Decisions

1. **Standardized Messages** — All messages are simple dicts `{"role": str, "content": str}`
2. **Single Source of Truth** — Session state managed in `state.py`
3. **Two-Step Payments** — `create_payment` → user confirms → `confirm_payment`
4. **Lazy Wallet Init** — Wallet initializes on first use, loads existing funds

---

## 🛠️ Technologies

| Component | Technology |
|-----------|------------|
| Frontend | Streamlit |
| LLM | Groq (Llama 3.3) |
| E-Cash | Cashu Protocol |
| Keys | BIP32 + BIP39 Mnemonic |

---

## 🚀 Setup

### Prerequisites

- Python 3.11+
- [Poetry](https://python-poetry.org/docs/#installation)
- Linux/macOS (SQLite issues on Windows NTFS)

### 1. Install dependencies

```bash
poetry install
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env`:

```env
GROQ_API_KEY=gsk_...          # Get from https://console.groq.com/keys
MINT_URL=https://mint.minibits.cash/Bitcoin  # Or https://testnut.cashu.space for testnet
CASHU_MNEMONIC=your twelve word mnemonic phrase here  # Optional: for persistent wallet
```

> ⚠️ Without `CASHU_MNEMONIC`, a temporary wallet is created and **funds will be lost on restart**.
To generate a `CASHU_MNEMONIC`, run the following terminal command with python:
```
python3 -c "from mnemonic import Mnemonic; print(Mnemonic('english').generate(strength=128))"
```

### 3. Run

```bash
cashu info
```

```bash
poetry run streamlit run main.py
```

---

## 📱 Usage

### Deposit Sats

1. Say: **"Deposit 100 sats"**
2. Scan the QR code with a Lightning wallet (e.g., Wallet of Satoshi)
3. After paying, say: **"I paid"**
4. Agent verifies and credits your balance

### Pay an Invoice

1. Paste a Lightning invoice: **"Pay lnbc..."**
2. Agent shows the amount and asks for confirmation
3. Say: **"Yes"** to confirm
4. Payment is executed

### Check Balance

Say: **"What's my balance?"**

---

## 🔧 Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `GROQ_API_KEY` | Groq API key (required) | - |
| `MINT_URL` | Cashu mint URL | - |
| `CASHU_MNEMONIC` | BIP39 mnemonic for persistent wallet | (generates temporary) |
| `MODEL_NAME` | LLM model | `llama-3.3-70b-versatile` |
| `DEBUG_MODE` | Show debug info in sidebar | `true` |

---

## ⚠️ Disclaimer

This software handles **real Bitcoin**. Use small amounts for testing. The developers are not responsible for any lost funds.

---

## 📚 Learn More

- 🎬 [Demo Video](https://youtu.be/bJ_QwsnB3HI) — See the agent in action
- 🌐 [Project Website](https://pedrosuffert.github.io/cde-report/index.html) — Full documentation
- [Cashu Protocol](https://cashu.space/) — Chaumian e-cash for Bitcoin
- [NUT Specifications](https://github.com/cashubtc/nuts) — Cashu protocol specs
- [Groq](https://groq.com/) — Fast LLM inference
