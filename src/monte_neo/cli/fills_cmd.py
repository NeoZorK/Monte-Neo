"""``monte-neo verify --fills FILE --ohlcv BARS``: audit the prices a backtest says it traded at."""

from __future__ import annotations

import argparse

from rich.console import Console

from monte_neo import disclaimer


def run_fills(args: argparse.Namespace, console: Console) -> int:
    """Run the fill audit; exit codes as ``verify`` (3 for an input error)."""
    from monte_neo.cli.verify_cmd import _finish
    from monte_neo.verify.fill_audit import audit_fills

    if not args.ohlcv:
        console.print("[red]--fills needs --ohlcv: the bars of the same instrument, stamped at their open[/]")
        return 3
    try:
        report = audit_fills(args.ohlcv, args.fills, fill_at=args.fill_at)
    except Exception as exc:  # input errors must not look like a verdict
        console.print(f"[red]fill audit failed: {exc}[/]")
        return 3
    return _finish(report, args, console)


def run_fills_demo(console: Console) -> int:
    """One rule, one series of pure noise around a random walk, two ways to book the fills."""
    from monte_neo.cli.verify_cmd import _VERDICT_STYLE, _render_summary
    from monte_neo.verify.fill_audit import audit_fills
    from monte_neo.verify.fill_demo import bounce_bars, reversal_fills

    bars = bounce_bars()
    console.print(
        "[bold]Demo:[/] a random walk whose closes bounce between bid and ask. The rule buys after a close at the bid and sells after a\n"
        "close at the ask. There is nothing to earn; only the booking of the fills differs.\n"
    )
    for name, book in (("booked at the close that gave the signal", "signal_close"), ("booked at the next open, with half a spread", "next_open")):
        report = audit_fills(bars, reversal_fills(bars, book))
        console.print(f"[bold]{name}[/]")
        console.print(f"[{_VERDICT_STYLE[report['verdict']]}]{report['verdict']}[/]  certificate {report['certificate_id']}")
        console.print(f"Profit per traded value: {report['metrics']['reported_bps_of_traded']:+.2f} bps reported, {report['metrics']['reachable_bps_of_traded']:+.2f} bps at a reachable price")
        _render_summary(report, console)
        console.print()
    console.print("Now try your own: [bold]monte-neo verify --ohlcv bars.csv --fills fills.csv[/]")
    console.print(f"[dim]{disclaimer.SHORT}[/]")
    return 0


__all__ = ["run_fills", "run_fills_demo"]
