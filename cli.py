"""
cli.py

Presentation Layer.

Single Responsibility:
    Handle all user interaction: argument parsing (Typer), rendering
    (Rich tables/prompts), and orchestrating calls into the `bot`
    package. No signing, HTTP, or validation logic lives here -- see
    bot/client.py, bot/orders.py, and bot/validators.py respectively.
"""

from __future__ import annotations

from typing import Any, Callable, Dict

import typer
from pydantic import ValidationError
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm
from rich.table import Table

from bot import orders
from bot.client import BinanceAPIError, MissingCredentialsError
from bot.validators import OrderRequest

app = typer.Typer(
    name="binance-futures-cli",
    help="Place orders on the Binance Futures Testnet (USDT-M).",
    add_completion=False,
)
console = Console()


def _build_summary_table(order: OrderRequest) -> Table:
    """Build a Rich table summarizing a validated order for user confirmation."""
    table = Table(title="Order Summary", show_header=True, header_style="bold cyan")
    table.add_column("Field", style="bold")
    table.add_column("Value")

    side_style = "green" if order.side == "BUY" else "red"
    table.add_row("Symbol", order.symbol)
    table.add_row("Side", f"[{side_style}]{order.side}[/{side_style}]")
    table.add_row("Type", order.order_type)
    table.add_row("Quantity", str(order.quantity))
    if order.price is not None:
        table.add_row("Price", str(order.price))
    if order.stop_price is not None:
        table.add_row("Stop Price", str(order.stop_price))
    if order.order_type == "LIMIT":
        table.add_row("Time In Force", order.time_in_force)
    return table


def _build_result_table(response: Dict[str, Any]) -> Table:
    """Build a Rich table displaying the final order execution result."""
    table = Table(title="Execution Result", show_header=True, header_style="bold green")
    table.add_column("Field", style="bold")
    table.add_column("Value")

    table.add_row("Order ID", str(response.get("orderId", "N/A")))
    table.add_row("Status", str(response.get("status", "N/A")))
    table.add_row("Executed Qty", str(response.get("executedQty", "N/A")))
    table.add_row("Symbol", str(response.get("symbol", "N/A")))
    table.add_row("Side", str(response.get("side", "N/A")))
    table.add_row("Type", str(response.get("type", "N/A")))
    return table


def _validate_or_exit(**kwargs: Any) -> OrderRequest:
    """Validate raw CLI input into an `OrderRequest`, exiting cleanly on failure."""
    try:
        return OrderRequest(**kwargs)
    except ValidationError as exc:
        console.print(Panel(str(exc), title="[bold red]Validation Error[/]", border_style="red"))
        raise typer.Exit(code=1)


def _confirm_and_execute(
    order: OrderRequest, submit_fn: Callable[[OrderRequest], Dict[str, Any]]
) -> None:
    """Display a summary, confirm with the user, then execute and show results.

    Args:
        order: The validated order to submit.
        submit_fn: A callable that takes the order and performs the
            actual API call, returning the Binance response dict.
    """
    console.print(_build_summary_table(order))

    if not Confirm.ask("[bold yellow]Submit this order to the Binance Futures Testnet?[/]"):
        console.print("[dim]Order cancelled by user.[/]")
        raise typer.Exit(code=0)

    try:
        with console.status("[bold cyan]Submitting order..."):
            response = submit_fn(order)
    except MissingCredentialsError as exc:
        console.print(
            Panel(str(exc), title="[bold red]Missing Credentials[/]", border_style="red")
        )
        raise typer.Exit(code=1)
    except BinanceAPIError as exc:
        console.print(
            Panel(
                f"HTTP {exc.status_code} | code={exc.code} | {exc.message}",
                title="[bold red]Binance API Error[/]",
                border_style="red",
            )
        )
        raise typer.Exit(code=1)

    console.print(_build_result_table(response))


@app.command()
def market(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair, e.g. BTCUSDT"),
    side: str = typer.Option(..., "--side", help="BUY or SELL"),
    quantity: float = typer.Option(..., "--quantity", "-q", help="Order quantity"),
) -> None:
    """Place a MARKET order."""
    order = _validate_or_exit(
        symbol=symbol, side=side.upper(), order_type="MARKET", quantity=quantity
    )
    _confirm_and_execute(
        order,
        lambda o: orders.place_market_order(o.symbol, o.side, o.quantity),
    )


@app.command()
def limit(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair, e.g. BTCUSDT"),
    side: str = typer.Option(..., "--side", help="BUY or SELL"),
    quantity: float = typer.Option(..., "--quantity", "-q", help="Order quantity"),
    price: float = typer.Option(..., "--price", "-p", help="Limit price"),
    time_in_force: str = typer.Option("GTC", "--tif", help="GTC, IOC, FOK, or GTX"),
) -> None:
    """Place a LIMIT order."""
    order = _validate_or_exit(
        symbol=symbol,
        side=side.upper(),
        order_type="LIMIT",
        quantity=quantity,
        price=price,
        time_in_force=time_in_force.upper(),
    )
    _confirm_and_execute(
        order,
        lambda o: orders.place_limit_order(
            o.symbol, o.side, o.quantity, o.price, o.time_in_force
        ),
    )


@app.command(name="stop-market")
def stop_market(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair, e.g. BTCUSDT"),
    side: str = typer.Option(..., "--side", help="BUY or SELL"),
    quantity: float = typer.Option(..., "--quantity", "-q", help="Order quantity"),
    stop_price: float = typer.Option(..., "--stop-price", help="Trigger price"),
) -> None:
    """Place a STOP_MARKET order."""
    order = _validate_or_exit(
        symbol=symbol,
        side=side.upper(),
        order_type="STOP_MARKET",
        quantity=quantity,
        stop_price=stop_price,
    )
    _confirm_and_execute(
        order,
        lambda o: orders.place_stop_market_order(o.symbol, o.side, o.quantity, o.stop_price),
    )


if __name__ == "__main__":
    app()
