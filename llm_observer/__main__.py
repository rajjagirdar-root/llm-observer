"""CLI entry point: python -m llm_observer"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ._dashboard_data import get_data_source, DataSource


def _default_dir() -> str:
    """Find telemetry dir relative to cwd."""
    candidates = [Path("data/telemetry"), Path("telemetry")]
    for c in candidates:
        if c.is_dir():
            return str(c)
    return "data/telemetry"


def _build_data_source(args: argparse.Namespace) -> DataSource:
    """Create the right DataSource from CLI args."""
    return get_data_source(
        source=args.source,
        directory=args.dir,
        url=getattr(args, "supabase_url", "") or "",
        key=getattr(args, "supabase_key", "") or "",
    )


def cmd_dashboard(args: argparse.Namespace) -> None:
    """Launch the web dashboard."""
    from ._dashboard import serve
    serve(
        host=args.host,
        port=args.port,
        telemetry_dir=args.dir,
        open_browser=not args.no_open,
        source=args.source,
        supabase_url=getattr(args, "supabase_url", "") or "",
        supabase_key=getattr(args, "supabase_key", "") or "",
    )


def cmd_runs(args: argparse.Namespace) -> None:
    """List runs in terminal."""
    ds = _build_data_source(args)
    runs = ds.load_all_runs()
    if not runs:
        print("No runs found.")
        return

    if args.json:
        print(json.dumps(runs, indent=2, default=str))
        return

    try:
        from rich.console import Console
        from rich.table import Table
    except ImportError:
        _runs_plain(runs)
        return

    console = Console()
    table = Table(title="LLM Observer Runs", show_lines=False)
    table.add_column("Run ID", style="cyan", no_wrap=True)
    table.add_column("Mode", style="magenta")
    table.add_column("Started", style="dim")
    table.add_column("Calls", justify="right")
    table.add_column("Cost", justify="right", style="bright_magenta")
    table.add_column("Tokens", justify="right")
    table.add_column("Errors", justify="right")
    table.add_column("Duration", justify="right", style="dim")

    for r in runs:
        errs = r.get("total_errors", 0)
        err_style = "red" if errs > 0 else "green"
        tokens = (r.get("total_input_tokens", 0) or 0) + (r.get("total_output_tokens", 0) or 0)
        table.add_row(
            (r.get("run_id", "") or "")[:12],
            r.get("mode", "-") or "-",
            _fmt_time(r.get("started_at", "")),
            str(r.get("total_calls", 0)),
            f"${r.get('total_cost_usd', 0):.4f}",
            _fmt_tokens(tokens),
            f"[{err_style}]{errs}[/{err_style}]",
            _fmt_ms(r.get("total_latency_ms", 0)),
        )

    console.print(table)


def cmd_show(args: argparse.Namespace) -> None:
    """Show run detail in terminal."""
    ds = _build_data_source(args)
    data = ds.load_run(args.run_id)
    if not data:
        print(f"Run not found: {args.run_id}")
        sys.exit(1)

    if args.json:
        print(json.dumps(data, indent=2, default=str))
        return

    try:
        from rich.console import Console
        from rich.table import Table
        from rich.panel import Panel
        from rich.text import Text
        from rich import box
    except ImportError:
        _show_plain(data)
        return

    console = Console()
    s = data["summary"]
    events = data.get("events", [])

    # Summary panel
    tokens_in = s.get("total_input_tokens", 0) or 0
    tokens_out = s.get("total_output_tokens", 0) or 0
    summary_text = (
        f"[cyan]Run:[/cyan] {s.get('run_id', '?')}\n"
        f"[cyan]Mode:[/cyan] {s.get('mode', '-')}  "
        f"[cyan]Pipeline:[/cyan] {s.get('pipeline_id', '-')}\n"
        f"[cyan]Started:[/cyan] {_fmt_time(s.get('started_at', ''))}\n"
        f"[cyan]Duration:[/cyan] {_fmt_ms(s.get('total_latency_ms', 0))}  "
        f"[cyan]Calls:[/cyan] {s.get('total_calls', 0)}  "
        f"[bright_magenta]Cost:[/bright_magenta] ${s.get('total_cost_usd', 0):.4f}\n"
        f"[cyan]Tokens:[/cyan] {_fmt_tokens(tokens_in)} in / {_fmt_tokens(tokens_out)} out  "
        f"[cyan]Errors:[/cyan] {'[red]' if s.get('total_errors') else '[green]'}{s.get('total_errors', 0)}{'[/red]' if s.get('total_errors') else '[/green]'}"
    )
    console.print(Panel(summary_text, title="Run Summary", border_style="blue"))

    # Provider breakdown
    providers = s.get("by_provider", [])
    if providers:
        pt = Table(title="Providers", box=box.SIMPLE)
        pt.add_column("Provider", style="cyan")
        pt.add_column("Calls", justify="right")
        pt.add_column("Cost", justify="right", style="bright_magenta")
        pt.add_column("Tokens", justify="right")
        pt.add_column("Avg Latency", justify="right", style="dim")
        pt.add_column("Errors", justify="right")
        for p in providers:
            ptokens = (p.get("total_input_tokens", 0) or 0) + (p.get("total_output_tokens", 0) or 0)
            perrs = p.get("error_count", 0)
            pt.add_row(
                p.get("provider", "?"),
                str(p.get("call_count", 0)),
                f"${p.get('total_cost_usd', 0):.4f}",
                _fmt_tokens(ptokens),
                _fmt_ms(p.get("avg_latency_ms", 0)),
                f"[{'red' if perrs else 'green'}]{perrs}[/{'red' if perrs else 'green'}]",
            )
        console.print(pt)

    # Events table
    if events:
        et = Table(title=f"Events ({len(events)})", box=box.SIMPLE)
        et.add_column("#", justify="right", style="dim", width=3)
        et.add_column("Provider", style="cyan", width=10)
        et.add_column("Model", width=20)
        et.add_column("Operation", style="bold", width=20)
        et.add_column("Latency", justify="right", width=8)
        et.add_column("Cost", justify="right", style="bright_magenta", width=8)
        et.add_column("Tokens", justify="right", width=10)
        et.add_column("Status", justify="center", width=6)

        for i, ev in enumerate(events, 1):
            ok = ev.get("success", True)
            tokens = f"{_fmt_tokens(ev.get('input_tokens', 0))}/{_fmt_tokens(ev.get('output_tokens', 0))}"
            status = "[green]OK[/green]" if ok else f"[red]{ev.get('error_category', 'ERR')}[/red]"
            et.add_row(
                str(i),
                ev.get("provider", "?"),
                _truncate(ev.get("model", "?"), 20),
                _truncate(ev.get("operation", "-"), 20),
                _fmt_ms(ev.get("latency_ms", 0)),
                f"${ev.get('estimated_cost_usd', 0):.4f}",
                tokens,
                status,
            )
        console.print(et)


def _runs_plain(runs: list) -> None:
    """Fallback plain-text run list when Rich is not installed."""
    fmt = "{:<14} {:<8} {:<22} {:>6} {:>10} {:>10} {:>6} {:>10}"
    print(fmt.format("Run ID", "Mode", "Started", "Calls", "Cost", "Tokens", "Errs", "Duration"))
    print("-" * 90)
    for r in runs:
        tokens = (r.get("total_input_tokens", 0) or 0) + (r.get("total_output_tokens", 0) or 0)
        print(fmt.format(
            (r.get("run_id", "") or "")[:12],
            r.get("mode", "-") or "-",
            _fmt_time(r.get("started_at", "")),
            r.get("total_calls", 0),
            f"${r.get('total_cost_usd', 0):.4f}",
            _fmt_tokens(tokens),
            r.get("total_errors", 0),
            _fmt_ms(r.get("total_latency_ms", 0)),
        ))


def _show_plain(data: dict) -> None:
    """Fallback plain-text run detail."""
    s = data["summary"]
    print(f"Run: {s.get('run_id', '?')}")
    print(f"Mode: {s.get('mode', '-')}  Pipeline: {s.get('pipeline_id', '-')}")
    print(f"Started: {_fmt_time(s.get('started_at', ''))}")
    print(f"Duration: {_fmt_ms(s.get('total_latency_ms', 0))}  Calls: {s.get('total_calls', 0)}  Cost: ${s.get('total_cost_usd', 0):.4f}")
    tokens_in = s.get("total_input_tokens", 0) or 0
    tokens_out = s.get("total_output_tokens", 0) or 0
    print(f"Tokens: {_fmt_tokens(tokens_in)} in / {_fmt_tokens(tokens_out)} out  Errors: {s.get('total_errors', 0)}")
    print()
    for i, ev in enumerate(data.get("events", []), 1):
        ok = "OK" if ev.get("success", True) else ev.get("error_category", "ERR")
        print(f"  {i}. [{ev.get('provider', '?')}] {ev.get('operation', '-')} - {_fmt_ms(ev.get('latency_ms', 0))} - ${ev.get('estimated_cost_usd', 0):.4f} - {ok}")


def _fmt_time(iso: str) -> str:
    if not iso:
        return "-"
    return str(iso)[:19].replace("T", " ")


def _fmt_tokens(v: int) -> str:
    if not v:
        return "0"
    if v >= 1_000_000:
        return f"{v / 1_000_000:.1f}M"
    if v >= 1_000:
        return f"{v / 1_000:.1f}K"
    return str(v)


def _fmt_ms(v: float) -> str:
    if not v:
        return "0ms"
    if v >= 1000:
        return f"{v / 1000:.1f}s"
    return f"{round(v)}ms"


def _truncate(s: str, n: int) -> str:
    if not s:
        return ""
    return s[:n - 1] + "\u2026" if len(s) > n else s


def _add_common(p: argparse.ArgumentParser) -> None:
    """Add common args to a subparser."""
    p.add_argument("--dir", default=_default_dir(), help="Telemetry directory (default: data/telemetry)")
    p.add_argument("--json", action="store_true", help="Output as JSON")
    p.add_argument("--source", choices=["auto", "local", "supabase"], default="auto",
                   help="Data source: auto (Supabase if env vars set, else local), local, or supabase")
    p.add_argument("--supabase-url", default="", help="Supabase URL (overrides LLM_OBSERVER_SUPABASE_URL)")
    p.add_argument("--supabase-key", default="", help="Supabase key (overrides LLM_OBSERVER_SUPABASE_KEY)")


def main() -> None:
    parser = argparse.ArgumentParser(prog="llm-observer", description="LLM Observer Dashboard & Viewer")
    _add_common(parser)

    sub = parser.add_subparsers(dest="command")

    dash = sub.add_parser("dashboard", help="Launch web dashboard")
    _add_common(dash)
    dash.add_argument("--port", type=int, default=8787, help="Port (default: 8787)")
    dash.add_argument("--host", default="127.0.0.1", help="Host (default: 127.0.0.1)")
    dash.add_argument("--no-open", action="store_true", help="Don't open browser")

    runs_p = sub.add_parser("runs", help="List runs in terminal")
    _add_common(runs_p)

    show = sub.add_parser("show", help="Show run detail")
    _add_common(show)
    show.add_argument("run_id", help="Run ID (or prefix)")

    args = parser.parse_args()

    if args.command is None or args.command == "dashboard":
        if not hasattr(args, "port"):
            args.port = 8787
        if not hasattr(args, "host"):
            args.host = "127.0.0.1"
        if not hasattr(args, "no_open"):
            args.no_open = False
        cmd_dashboard(args)
    elif args.command == "runs":
        cmd_runs(args)
    elif args.command == "show":
        cmd_show(args)


if __name__ == "__main__":
    main()
