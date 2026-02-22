"""Console sink — Rich table summary at end of run."""

from __future__ import annotations

import logging

from .._types import LLMEvent, RunSummary

logger = logging.getLogger(__name__)


class ConsoleSink:
    """Prints a summary table to the console at run completion."""

    def __init__(self, verbose: bool = False):
        self.verbose = verbose

    def emit(self, event: LLMEvent) -> None:
        if not self.verbose:
            return
        # In verbose mode, log each event with content previews
        status = "OK" if event.success else "ERR"
        logger.info(
            "[LLM] %s %s/%s %s %.0fms in=%d out=%d $%.4f",
            status, event.provider, event.model, event.operation,
            event.latency_ms, event.input_tokens, event.output_tokens,
            event.estimated_cost_usd,
        )
        if event.input_preview:
            # Truncate for console readability
            preview = event.input_preview[:500]
            if len(event.input_preview) > 500:
                preview += "..."
            logger.info("[LLM]   INPUT:  %s", preview)
        if event.output_preview:
            preview = event.output_preview[:500]
            if len(event.output_preview) > 500:
                preview += "..."
            logger.info("[LLM]   OUTPUT: %s", preview)

    def on_run_complete(self, summary: RunSummary) -> None:
        try:
            from rich.console import Console
            from rich.table import Table

            console = Console()
            table = Table(title=f"LLM Observer Summary — run {summary.run_id}")
            table.add_column("Metric", style="cyan")
            table.add_column("Value", justify="right")

            table.add_row("Pipeline", summary.pipeline_id)
            table.add_row("Mode", summary.mode)
            table.add_row("Total Calls", str(summary.total_calls))
            table.add_row("Total Input Tokens", f"{summary.total_input_tokens:,}")
            table.add_row("Total Output Tokens", f"{summary.total_output_tokens:,}")
            table.add_row("Total Cost", f"${summary.total_cost_usd:.4f}")
            table.add_row("Total Errors", str(summary.total_errors))
            table.add_row("Error Rate", f"{summary.error_rate:.1%}")
            table.add_row("Total Latency", f"{summary.total_latency_ms:,.0f}ms")

            console.print(table)

            if summary.by_provider:
                provider_table = Table(title="By Provider")
                provider_table.add_column("Provider", style="cyan")
                provider_table.add_column("Calls", justify="right")
                provider_table.add_column("Tokens (in/out)", justify="right")
                provider_table.add_column("Cost", justify="right")
                provider_table.add_column("Avg Latency", justify="right")
                provider_table.add_column("P95 Latency", justify="right")

                for p in summary.by_provider:
                    provider_table.add_row(
                        p.provider,
                        str(p.call_count),
                        f"{p.total_input_tokens:,}/{p.total_output_tokens:,}",
                        f"${p.total_cost_usd:.4f}",
                        f"{p.avg_latency_ms:,.0f}ms",
                        f"{p.p95_latency_ms:,.0f}ms",
                    )
                console.print(provider_table)

        except ImportError:
            # Fallback to plain text
            print(f"\n--- LLM Observer Summary (run {summary.run_id}) ---")
            print(f"Pipeline: {summary.pipeline_id} | Mode: {summary.mode}")
            print(f"Calls: {summary.total_calls} | Errors: {summary.total_errors}")
            print(f"Tokens: {summary.total_input_tokens:,} in / {summary.total_output_tokens:,} out")
            print(f"Cost: ${summary.total_cost_usd:.4f}")
            print(f"Latency: {summary.total_latency_ms:,.0f}ms")
            print("---")
