"""CLI display helpers and async bridge."""

import asyncio
import concurrent.futures
import json

import click


_STATUS_DISPLAY = {
    "enabled": "OK",
    "disabled_by_config": "DISABLED (config)",
    "unavailable_missing_key": "MISSING KEY",
    "temporarily_disabled_after_failures": "COOLDOWN",
    "budget_exhausted": "BUDGET EXHAUSTED",
    "degraded": "DEGRADED",
    "healthy": "HEALTHY",
}


def _run(coro):
    """Run an async coroutine from sync context."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor() as pool:
            return pool.submit(asyncio.run, coro).result()
    return asyncio.run(coro)


def emit_json(payload):
    click.echo(json.dumps(payload, indent=2))


def workflow_to_dict(result):
    return {
        "run_id": result.run_id,
        "kind": result.kind.value,
        "status": result.status.value,
        "target": result.target,
        "created_at": result.created_at.isoformat() if result.created_at else None,
        "started_at": result.started_at.isoformat() if result.started_at else None,
        "finished_at": result.finished_at.isoformat() if result.finished_at else None,
        "status_url": result.status_url,
        "snapshot_dir": result.snapshot_dir,
        "report_path": result.report_path,
        "manifest_path": result.manifest_path,
        "artifacts": [artifact.__dict__ for artifact in result.artifacts],
        "documents": [
            {
                **document.__dict__,
                "egress": getattr(document, "egress", None),
                "machine": getattr(document, "machine", None),
            }
            for document in result.documents
        ],
        "citations": [citation.__dict__ for citation in result.citations],
        "summary_sections": [section.__dict__ for section in result.summary_sections],
        "metadata": result.metadata,
        "error": result.error,
    }


def print_workflow_result(result, as_json: bool):
    if as_json:
        emit_json(workflow_to_dict(result))
        return

    click.echo(f"Run: {result.run_id}")
    click.echo(f"Workflow: {result.kind.value}")
    click.echo(f"Status: {result.status.value}")
    click.echo(f"Target: {result.target}")
    click.echo(f"Snapshot: {result.snapshot_dir}")
    if result.report_path:
        click.echo(f"Report: {result.report_path}")
    if result.manifest_path:
        click.echo(f"Manifest: {result.manifest_path}")
    if result.error:
        click.echo(f"Error: {result.error}")
    if result.summary_sections:
        click.echo()
        for section in result.summary_sections:
            click.echo(section.heading)
            click.echo(section.body)
            if section.citation_ids:
                click.echo(f"Citations: {', '.join(section.citation_ids)}")
            click.echo()
