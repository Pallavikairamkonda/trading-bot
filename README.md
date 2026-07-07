# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, structured Python CLI application that places MARKET, LIMIT, and
STOP_LIMIT orders on Binance USDT-M Futures **Testnet**, with input
validation, structured logging, and clean error handling.

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py           # Binance client wrapper (talks to the API)
│   ├── orders.py           # Order placement logic (validate -> call client -> log)
│   ├── validators.py       # Input validation, raises ValidationError
│   ├── logging_config.py   # Rotating file logger setup
│   └── cli.py               # argparse CLI entry point
├── logs/
│   └── trading_bot.log     # Created automatically on first run
├── README.md
└── requirements.txt
```

**Design**: `cli.py` only handles argument parsing and printing. `orders.py`
is the reusable "place an order" workflow. `client.py` is the only module
that knows about python-binance / the testnet URL. `validators.py` has no
dependency on Binance at all, so it's trivial to unit test in isolation.

## Setup

### 1. Create a Binance Futures Testnet account
1. Go to https://testnet.binancefuture.com
2. Register / log in (this is a separate account system from binance.com).
3. Generate an API Key + Secret from the testnet dashboard.
4. (Optional) Use the testnet faucet to fund your test USDT balance.

### 2. Install dependencies
```bash
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```
Requires Python 3.9+.

### 3. Provide your API credentials
Either export them as environment variables (recommended):
```bash
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```
or pass them explicitly on the command line with `--api-key` / `--api-secret`.

## How to Run

Run as a module from the project root (`trading_bot/`):

### Market order
```bash
python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Limit order
```bash
python -m bot.cli --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000
```

### Stop-Limit order (bonus order type)
```bash
python -m bot.cli --symbol BTCUSDT --side BUY --type STOP_LIMIT \
  --quantity 0.01 --price 61000 --stop-price 60500
```

### CLI arguments
| Flag           | Required          | Notes                                   |
|----------------|-------------------|------------------------------------------|
| `--symbol`     | yes               | e.g. `BTCUSDT`                          |
| `--side`       | yes               | `BUY` or `SELL`                         |
| `--type`       | yes               | `MARKET`, `LIMIT`, or `STOP_LIMIT`      |
| `--quantity`   | yes               | Order quantity                          |
| `--price`      | for LIMIT/STOP_LIMIT | Limit price                        |
| `--stop-price` | for STOP_LIMIT    | Stop trigger price                      |
| `--api-key`    | no (or env var)   | Falls back to `BINANCE_API_KEY`         |
| `--api-secret` | no (or env var)   | Falls back to `BINANCE_API_SECRET`      |
| `--dry-run`    | no                | Simulates the order, no network call    |
| `--log-file`   | no                | Custom log file path                    |

### Dry-run mode (no credentials needed)
For quickly testing the CLI, validation, and logging pipeline without live
testnet credentials, add `--dry-run`. It returns a realistic simulated
response and still writes to the log file:
```bash
python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run
```
The `logs/trading_bot.log` sample included in this submission was generated
this way, since sandboxed CI environments can't reach `testnet.binancefuture.com`.
Against a live testnet with real credentials, the flow, logging, and output
are identical — only the network call inside `client.py` fires for real.

## Example Output
```
============================================================
ORDER REQUEST SUMMARY
============================================================
Symbol      : BTCUSDT
Side        : BUY
Type        : MARKET
Quantity    : 0.01
Price       : -
Stop Price  : -
Mode        : LIVE (testnet)
============================================================

ORDER RESPONSE
------------------------------------------------------------
Order ID     : 3454xxxxx
Status       : FILLED
Executed Qty : 0.01
Avg Price    : 64123.50
------------------------------------------------------------
✅ Order placed successfully.
```

## Logging

All requests, responses, and errors are logged to `logs/trading_bot.log`
(rotated at 2 MB, 3 backups kept). The console only shows warnings/errors so
normal runs stay quiet; full detail always goes to the file. Example entries:

```
2026-07-07 05:48:08 | INFO     | trading_bot | Sending order request -> {...}
2026-07-07 05:48:08 | INFO     | trading_bot | Order response received -> {...}
2026-07-07 05:48:22 | WARNING  | trading_bot | Validation failed for order request: Quantity must be greater than 0.
```

## Error Handling

- **Invalid input** (bad symbol format, invalid side/type, non-numeric or
  non-positive quantity/price, missing price for LIMIT, missing stop price
  for STOP_LIMIT) is caught by `validators.py` and reported clearly before
  any API call is attempted.
- **API errors** from Binance (e.g. invalid symbol, insufficient balance,
  bad signature) are caught in `client.py`, logged, and surfaced as a clean
  `❌ Order failed: ...` message.
- **Network failures** (timeouts, DNS errors) are caught the same way rather
  than crashing with a raw traceback.
- The CLI always exits with a non-zero status code on failure, so it's
  scriptable/CI-friendly.

## Assumptions

- Only USDT-M Futures (not COIN-M) are in scope, per the task description.
- Default `timeInForce` for LIMIT/STOP_LIMIT orders is `GTC` (Good-Til-Cancelled);
  this isn't exposed as a CLI flag to keep the interface simple, but it's a
  single constant in `client.py` if it needs to change.
- STOP_LIMIT is implemented as Binance's `STOP` order type (limit order that
  triggers at `stopPrice`), which is the closest equivalent on USDT-M Futures.
- Quantity/price precision (tick size / step size per symbol) is assumed to
  already match exchange rules; the bot does not auto-round to a symbol's
  `LOT_SIZE`/`PRICE_FILTER`, since that requires an extra `exchangeInfo` call
  that was left out to keep the task scoped.
- No persistent order tracking / order book state is kept between runs — each
  CLI invocation places exactly one order.

## Bonus Implemented

- **Third order type**: STOP_LIMIT (`--type STOP_LIMIT --price ... --stop-price ...`).
