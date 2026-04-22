# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small Python application that places **MARKET**, **LIMIT**, and **STOP-LIMIT** orders
on the Binance USDT-M Futures **Testnet** via its REST API, with proper input
validation, structured logging, and clean exception handling.

Built as the Python Developer application task for **Primetrade.ai**.

---

## Features

- ✅ **MARKET** and **LIMIT** orders, **BUY** and **SELL** sides
- ✅ **STOP-LIMIT** as a third order type (bonus)
- ✅ CLI input via `argparse` **and** an interactive menu mode (`--interactive`)
- ✅ Strict input validation (symbol, side, type, quantity, price, stop-price)
- ✅ Clear console output — order summary, `orderId`, `status`, `executedQty`, `avgPrice`
- ✅ Rotating log file at `logs/trading_bot.log` capturing every API request,
  response, and error (credentials and signatures are **never** logged)
- ✅ Separated layers — `bot/client.py` (API) is independent of `cli.py` (UX)
- ✅ `--dry-run` flag to validate input and log intent without sending an order

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py           # Binance Futures REST client wrapper (HMAC-SHA256 signing)
│   ├── orders.py           # Order placement logic (MARKET / LIMIT / STOP_LIMIT)
│   ├── validators.py       # CLI input validation
│   └── logging_config.py   # Centralized logging (rotating file + console)
├── cli.py                  # CLI entry point
├── requirements.txt
├── README.md
└── logs/
    └── trading_bot.log     # auto-created on first run
```

---

## Setup

### 1. Create a Binance Futures Testnet account

Register and log in at <https://testnet.binancefuture.com>.
You'll receive 15,000 USDT of testnet funds on first login.

### 2. Generate API credentials

On the testnet dashboard, open the **API Key** tab at the bottom of the page
and click **Create API Key**. Copy both the **API Key** and **Secret Key** —
the secret is shown only once.

### 3. Install dependencies

```bash
git clone <your-repo-url> trading_bot
cd trading_bot

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

Python 3.9+ is recommended.

### 4. Export your credentials

```bash
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```

On Windows PowerShell:

```powershell
$env:BINANCE_API_KEY     = "your_testnet_api_key"
$env:BINANCE_API_SECRET  = "your_testnet_api_secret"
```

You can also pass `--api-key` / `--api-secret` as CLI flags, but environment
variables are preferred so secrets don't land in your shell history.

---

## How to Run

### Flag mode (scriptable)

```bash
# MARKET BUY
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# LIMIT SELL
python cli.py --symbol BTCUSDT --side SELL --type LIMIT \
              --quantity 0.01 --price 120000

# STOP-LIMIT BUY (bonus order type)
python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT \
              --quantity 0.01 --price 118000 --stop-price 119000

# Validate without sending
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run
```

### Interactive mode (enhanced UX)

```bash
python cli.py --interactive
```

You'll be walked through numbered menus for symbol, side, order type, and the
relevant price fields — useful if you don't want to remember flags.

### Example output

```
=== Order Request Summary ===
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.01
=============================

=== Order Response ===
  orderId     : 4028123456
  status      : FILLED
  executedQty : 0.010
  avgPrice    : 67842.50
  symbol      : BTCUSDT
======================

SUCCESS: order placed on Binance Futures Testnet.
```

---

## Logging

All activity is written to `logs/trading_bot.log` with a rotating handler
(1 MB per file, 3 backups):

- `INFO` — order summaries, API successes
- `DEBUG` — full request parameters and full response bodies (file only)
- `ERROR` — network failures, Binance error codes, validation failures
- `EXCEPTION` — full tracebacks for unexpected errors

**Never logged:** the API secret, the HMAC signature.

The console stream shows `INFO` and above in a compact format.

---

## Exit Codes

| Code | Meaning                                                   |
|------|-----------------------------------------------------------|
| 0    | Order placed successfully (or dry-run completed)          |
| 1    | Order rejected by Binance / unexpected error during send  |
| 2    | Invalid CLI input or missing credentials                  |
| 3    | Cannot reach the testnet (ping failed)                    |

---

## Assumptions

- Target is **USDT-M Futures** (base URL `https://testnet.binancefuture.com`,
  endpoint `/fapi/v1/order`).
- The user's testnet account is configured with sufficient testnet USDT
  balance and default leverage for the chosen symbol.
- Symbols are validated as alphanumeric uppercase (e.g. `BTCUSDT`); the bot
  does not pre-fetch `exchangeInfo` to verify tick size or lot size — it
  relies on Binance's server-side validation and surfaces any `-1xxx` error
  codes back to the user.
- `LIMIT` and `STOP_LIMIT` orders default to `timeInForce=GTC`
  (Good-Till-Cancel), which is the most common choice.
- `STOP_LIMIT` is implemented using Binance's `STOP` order type with both
  `price` (limit) and `stopPrice` (trigger).
- Numeric values are handled with `decimal.Decimal` to avoid floating-point
  rounding issues in order quantities and prices.
- No automatic retries — network failures surface immediately so the operator
  can decide whether to re-send.

---

## Dependencies

Only one hard dependency:

```
requests>=2.31.0
```

The assignment permits either `python-binance` or direct REST calls. This
implementation uses direct REST calls with `requests` for transparency and
a smaller dependency surface.

---

## Troubleshooting

| Symptom                                          | Likely cause                                                  |
|--------------------------------------------------|---------------------------------------------------------------|
| `code=-2015 Invalid API-key, IP, or permissions` | Regenerate testnet keys; ensure you are on testnet, not live. |
| `code=-1021 Timestamp for this request...`       | System clock drift — sync your clock (NTP).                   |
| `code=-1111 Precision is over the maximum`       | Quantity/price has too many decimals for the symbol's filter. |
| `code=-2010 Account has insufficient balance`    | Top up testnet USDT from the faucet on the dashboard.         |
| `ERROR: cannot reach Binance Futures Testnet`    | Check internet/firewall/VPN; verify `testnet.binancefuture.com` is reachable. |

---

## License

Provided for evaluation by Primetrade.ai.
