# Binance Futures Testnet Trading Bot

A small, production-minded Python 3 CLI application that places USDT-M Futures orders on **Binance Futures Testnet only**. It supports BUY and SELL MARKET and LIMIT orders, validates input and exchange filters, signs requests with HMAC SHA-256, and writes structured request/response/error logs.

> This project is intentionally locked to `https://testnet.binancefuture.com`. It cannot be configured to send orders to Binance production.

## Project structure

```text
trading_bot/
|-- bot/
|   |-- __init__.py
|   |-- cli.py                 # argparse CLI and display output
|   |-- client.py              # signed Binance Futures Testnet REST client
|   |-- exceptions.py          # application error types
|   |-- logging_config.py      # JSON-line run.log setup
|   |-- orders.py              # exchange-filter checks and order placement
|   `-- validators.py          # CLI input validation
|-- sample_logs/
|   |-- limit_order.log        # representative LIMIT-order log
|   `-- market_order.log       # representative MARKET-order log
|-- .env.example
|-- .gitignore
|-- main.py
|-- README.md
`-- requirements.txt
```

## Installation

1. Install Python 3.10 or later.
2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # Windows PowerShell
   .\.venv\Scripts\Activate.ps1
   # macOS/Linux
   source .venv/bin/activate
   ```

3. No package installation is required: the bot uses the Python standard library only. `requirements.txt` is included for repository tooling and documents this explicitly.

## Binance Testnet API key setup

1. Register and activate an account at the [Binance Futures Testnet](https://testnet.binancefuture.com/).
2. Create Testnet API credentials there. Do not use production Binance credentials.
3. Copy `.env.example` to `.env` and add your Testnet values:

   ```text
   BINANCE_API_KEY=your_testnet_api_key
   BINANCE_API_SECRET=your_testnet_api_secret
   ```

`.env` is ignored by Git. Never hardcode or commit credentials.

## Usage

Run commands from the project root. Arguments are case-insensitive and are normalized to uppercase.

### MARKET BUY

```bash
python main.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### MARKET SELL

```bash
python main.py --symbol BTCUSDT --side SELL --type MARKET --quantity 0.001
```

### LIMIT BUY

```bash
python main.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 60000
```

### LIMIT SELL

```bash
python main.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000
```

Specify a custom log path if required:

```bash
python main.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --log-file logs/run.log
```

### Safe dry run

Validate and display a request without API credentials, network access, or placing an order:

```bash
python main.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 60000 --dry-run
```

`--price` is required for LIMIT orders and forbidden for MARKET orders. The bot additionally obtains Binance Testnet `exchangeInfo` before every order, rejecting symbols that are not tradable and quantities/prices that do not match the instrument's current step/tick filters.

## Expected CLI output

Successful MARKET order response (values will differ):

```text
Order Summary
--------------------------------
Symbol:   BTCUSDT
Side:     BUY
Type:     MARKET
Quantity: 0.001

Order Response
--------------------------------
Order ID:          123456789
Status:            FILLED
Executed Quantity: 0.001
Average Price:     65000.00

Success: Order was accepted by Binance Futures Testnet.
```

A pending LIMIT order can return `Status: NEW`, `Executed Quantity: 0`, and no average price. Failures are printed clearly, for example:

```text
Failure: price is required for a LIMIT order.
```

## Logging

Each execution writes JSON lines to `run.log` by default. The log includes UTC timestamp, API request metadata, API response, errors, and successful order messages. API signatures and secrets are excluded from logs.

The assignment requests one log from each order type. Because this submission does not include personal Testnet credentials, representative formats are included at:

- `sample_logs/market_order.log`
- `sample_logs/limit_order.log`

After adding credentials, run one MARKET and one LIMIT command; your resulting `run.log` is the credential-backed evidence to submit. Do not commit it if it contains information you do not wish to share.

## Screenshots

Screenshot placeholder: run either example above in a terminal and capture the Order Summary and Order Response. A live screenshot is not included because no Testnet credentials were provided and the bot must not fabricate an actual trading result.

## Validation and error handling

- CLI validation: invalid/empty symbol syntax, side, order type, non-numeric or non-positive quantity/price, and missing/unwanted price.
- Exchange validation: unknown or non-trading symbol, quantity range/step size, and LIMIT price range/tick size.
- Runtime handling: missing credentials/configuration, authentication failures, API errors, network failures, timeouts, and non-JSON responses.

The process returns exit code `1` for expected failures and logs the error context to `run.log`.
Dry runs are logged as successful local validations and never contact Binance.

## Tests

Run the offline test suite without Testnet credentials:

```bash
python -m unittest discover -s tests -v
```

## Assumptions

- API credentials have permission to trade on Binance Futures **Testnet USDT-M**.
- The account has sufficient Testnet balance and uses its existing futures account/margin settings.
- Orders use Binance default position mode. No leverage, position-side, reduce-only, or risk-management parameters are set by this simplified assessment bot.
- LIMIT orders use `GTC` (Good Till Cancelled).
- The Python standard library is used directly rather than an SDK to keep signing, endpoint selection, and testnet restriction explicit.
