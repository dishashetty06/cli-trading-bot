# CLI Trading Bot

A robust Command Line Interface (CLI) application for executing trades on the Binance Futures Testnet (USDT-M).

This project demonstrates networking fundamentals by implementing hand-rolled REST HTTP requests and manual HMAC-SHA256 payload signing.

## 🏗️ Architecture & Features

The codebase enforces strict separation of concerns, heavily inspired by high-performance trading systems:

- **Presentation Layer (`cli.py`):** Utilizes `Typer` and `Rich` for a premium, interactive terminal UX. Completely isolated from business logic.
- **Network Layer (`bot/client.py`):** Handles secure REST connections, HMAC SHA256 signature generation, and exception handling for API/network drops.
- **Business Logic Layer (`bot/orders.py`):** Constructs payloads and routes conditional orders (like `STOP_MARKET`) to Binance's modern algorithmic engine (`/fapi/v1/algoOrder`).
- **Validation Layer (`bot/validators.py`):** Uses `Pydantic` to rigorously enforce data integrity before any network bandwidth is consumed.
- **Logging Layer (`bot/logging_config.py`):** Maintains a rotating `bot.log` file tracking all encrypted requests and responses.

---

## ⚙️ Setup Steps

### 1. Prerequisites

Ensure you have **Python 3.8+** installed on your system.

### 2. Install Dependencies

Clone the repository and install the required packages (a virtual environment is highly recommended).

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

3. Environment Variables
   You must generate API keys from the Binance Futures Testnet.
   Create a file named .env in the root directory (alongside cli.py) and add your credentials:

```bash
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_secret_key_here
```

### 🚀 How to Run Examples
The CLI provides an interactive confirmation menu before executing any trades to prevent accidental submissions. Run the following commands from the root directory:

1. MARKET Order
   Executes immediately at the best available current market price.

```bash
python cli.py market --symbol BTCUSDT --side BUY --quantity 0.01
```

2. LIMIT Order
   Places an order in the order book at a specific target price.

```bash
python cli.py limit --symbol BTCUSDT --side SELL --quantity 0.01 --price 95000.00
```

3. STOP-MARKET Order (Bonus Feature)
   Places a conditional trigger order. The system routes this securely to the /fapi/v1/algoOrder endpoint.
   (Note: For a SELL STOP, the --stop-price must be strictly lower than the current market price).

```bash
python cli.py stop-market --symbol BTCUSDT --side SELL --quantity 0.01 --stop-price 50000.00
```

### 📜 Logs & Auditing
All network interactions, including beautifully formatted API success messages and parsed error codes, are automatically written to a rotating bot.log file in the root directory. Raw HMAC signatures and secrets are explicitly redacted from all logging outputs to maintain security.
