"""CLI commands for provider budgets and balance management."""

import asyncio
import sys

import click

from argus.cli.display import _run


@click.command(name="budgets")
def budgets():
    """Show provider budget status."""
    from argus.broker.router import create_broker
    from argus.models import ProviderName

    broker = create_broker()
    click.echo("Provider budgets:")
    for pname in ProviderName:
        remaining = broker.budget_tracker.get_remaining_budget(pname)
        usage = broker.budget_tracker.get_monthly_usage(pname)
        count = broker.budget_tracker.get_usage_count(pname)
        exhausted = broker.budget_tracker.is_budget_exhausted(pname)

        unit = "USD" if pname == ProviderName.VALYU else "queries"

        if unit == "USD":
            budget_str = f"${remaining:,.2f}" if remaining is not None else "unlimited"
            usage_str = f"${usage:,.2f}"
        else:
            budget_str = f"{remaining:.0f} queries" if remaining is not None else "unlimited"
            usage_str = f"{usage:.0f} queries"

        status = "EXHAUSTED" if exhausted else "ok"
        click.echo(
            f"  {pname.value:12s} remaining={budget_str:14s} "
            f"used={usage_str:12s} calls={count} [{status}]"
        )

    store = broker.budget_tracker._store
    if store:
        balances = store.get_all_token_balances()
        if balances:
            click.echo()
            click.echo("Token balances:")
            for service, info in balances.items():
                click.echo(f"  {service:12s} balance={info['balance']:,.0f} tokens")


@click.command(name="check-balances")
def check_balances():
    """Probe all providers for live credit/balance info and cache results."""
    from argus.broker.router import create_broker
    from argus.broker.balance_check import check_all_balances, persist_balances

    broker = create_broker()

    api_keys = {}
    for pname, provider in broker._providers.items():
        cfg = provider._config if hasattr(provider, "_config") else None
        if cfg and getattr(cfg, "api_key", None):
            api_keys[pname] = cfg.api_key

    if not api_keys:
        click.echo("No API keys configured. Nothing to check.")
        return

    click.echo(f"Checking balances for {len(api_keys)} providers...")
    balances = asyncio.get_event_loop().run_until_complete(check_all_balances(api_keys))

    store = broker.budget_tracker._store
    persist_balances(balances, store)

    click.echo()
    for b in balances:
        if b.error:
            click.echo(f"  {b.provider.value:12s} ERROR: {b.error}")
        elif b.remaining is not None:
            if b.unit == "usd":
                limit_str = f"/${b.limit:,.2f}" if b.limit else ""
                remaining = f"${b.remaining:,.2f}"
            else:
                limit_str = f"/{b.limit:.0f}" if b.limit else ""
                remaining = f"{b.remaining:.0f}"
            click.echo(f"  {b.provider.value:12s} {remaining} {b.unit} remaining {limit_str} (via {b.source})")
        else:
            click.echo(f"  {b.provider.value:12s} no credit data available")

    if store:
        click.echo(f"\nCached to {broker.budget_tracker._store._db_path}")
    click.echo("\nRun 'argus budgets' to see combined status.")


@click.command(name="set-balance")
@click.option("--service", "-s", required=True, help="Service name (e.g. jina)")
@click.option("--balance", "-b", required=True, type=float, help="Current token balance")
def set_balance(service, balance):
    """Set a token balance for an extraction service."""
    from argus.broker.router import create_broker

    broker = create_broker()
    store = broker.budget_tracker._store
    if store is None:
        click.echo("Budget persistence not enabled. Set ARGUS_BUDGET_DB_PATH in .env", err=True)
        sys.exit(1)

    store.set_token_balance(service, balance)
    click.echo(f"Set {service} balance to {balance:,.0f} tokens")
