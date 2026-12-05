"""MCP server initialization — multi-client configuration writer."""

import json
import re
import sys
from pathlib import Path

import click


def _build_entry(remote_url: str | None, api_key: str | None, transport: str) -> tuple[dict, dict, str]:
    """Build MCP entries for local stdio or remote transport."""
    argus_bin = str(Path(sys.argv[0]).resolve())

    if remote_url:
        path = "/mcp" if transport == "streamable-http" else "/sse"
        mcp_url = remote_url.rstrip("/") + path
        entry = {"type": "http" if transport == "streamable-http" else "sse", "url": mcp_url}
        if api_key:
            entry["headers"] = {"Authorization": f"Bearer {api_key}"}
        mode = f"remote {transport} ({mcp_url})"

        opencode_entry = {
            "type": "remote",
            "url": entry["url"],
            "enabled": True,
        }
        if api_key:
            opencode_entry["headers"] = {"Authorization": f"Bearer {api_key}"}
    else:
        entry = {
            "command": argus_bin,
            "args": ["mcp", "serve"],
            "description": "Argus search broker",
        }
        mode = "local stdio"

        opencode_entry = {
            "type": "local",
            "command": [argus_bin, "mcp", "serve"],
            "enabled": True,
            "timeout": 10000,
        }

    return entry, opencode_entry, mode


def _write_claude_cursor_config(paths: list[Path], entry: dict, mode: str) -> list[str]:
    """Write MCP config for Claude Code / Cursor / Claude Desktop."""
    updated_paths = []
    for config_path in paths:
        if not config_path.parent.exists():
            continue
        if config_path.name == "mcp.json" and config_path.parent.name == ".cursor":
            config_path.parent.mkdir(exist_ok=True)

        config_path.touch(mode=0o644, exist_ok=True)
        try:
            data = json.loads(config_path.read_text()) if config_path.stat().st_size else {}
        except json.JSONDecodeError:
            data = {}

        servers = data.setdefault("mcpServers", {})
        if "argus" in servers and servers["argus"] == entry:
            updated_paths.append(str(config_path))
            continue

        if "argus" in servers:
            if not click.confirm(f"argus MCP config already exists in {config_path}. Overwrite?", default=False):
                continue

        servers["argus"] = entry
        config_path.write_text(json.dumps(data, indent=2) + "\n")
        updated_paths.append(str(config_path))

    return updated_paths


def _write_opencode_config(opencode_path: Path, entry: dict, mode: str, global_: bool):
    """Write MCP config for OpenCode."""
    if global_ and not opencode_path.parent.exists():
        click.echo("\nOpenCode — ~/.config/opencode/ not found; is OpenCode installed?")
        return

    opencode_path.parent.mkdir(parents=True, exist_ok=True)
    opencode_path.touch(mode=0o644, exist_ok=True)
    try:
        data = json.loads(opencode_path.read_text()) if opencode_path.stat().st_size else {}
    except json.JSONDecodeError:
        data = {}

    servers = data.setdefault("mcp", {})
    if "argus" in servers and servers["argus"] != entry:
        if not click.confirm(f"argus MCP config already exists in {opencode_path}. Overwrite?", default=False):
            return

    servers["argus"] = entry
    opencode_path.write_text(json.dumps(data, indent=2) + "\n")
    click.echo(f"\nOpenCode — updated {opencode_path} with argus MCP ({mode})")


def _print_gemini_command(remote_url: str | None, api_key: str | None, transport: str):
    """Print the gemini mcp add command."""
    argus_bin = str(Path(sys.argv[0]).resolve())
    click.echo("\nGemini CLI — run once to register:")
    if remote_url:
        path = "/mcp" if transport == "streamable-http" else "/sse"
        mcp_url = remote_url.rstrip("/") + path
        t_flag = "http" if transport == "streamable-http" else "sse"
        if api_key:
            click.echo(f"  gemini mcp add argus {mcp_url} -t {t_flag} -H \"Authorization: Bearer {api_key}\"")
        else:
            click.echo(f"  gemini mcp add argus {mcp_url} -t {t_flag}")
    else:
        click.echo(f"  gemini mcp add argus {argus_bin} mcp serve")


def _write_codex_config(remote_url: str | None, api_key: str | None, transport: str):
    """Write MCP config for Codex CLI."""
    argus_bin = str(Path(sys.argv[0]).resolve())
    toml_path = Path.home() / ".codex" / "config.toml"
    if not toml_path.parent.exists():
        click.echo("\nCodex — ~/.codex/ not found; is Codex installed?")
        return

    toml_text = toml_path.read_text() if toml_path.exists() else ""

    if remote_url:
        path = "/mcp" if transport == "streamable-http" else "/sse"
        codex_url = remote_url.rstrip("/") + path
        new_section = (
            f"\n[mcp_servers.argus]\n"
            f'url = "{codex_url}"\n'
            f'bearer_token_env_var = "ARGUS_API_KEY"\n'
        )
    else:
        new_section = (
            f"\n[mcp_servers.argus]\n"
            f'command = "{argus_bin}"\n'
            f'args = ["mcp", "serve"]\n'
        )

    if "[mcp_servers.argus]" in toml_text:
        toml_text = re.sub(
            r"(?ms)\n\[mcp_servers\.argus\].*?(?=\n\[|\Z)",
            new_section,
            toml_text,
        )
    else:
        toml_text = toml_text.rstrip("\n") + new_section

    toml_path.write_text(toml_text)
    click.echo(f"\nCodex — updated ~/.codex/config.toml with argus MCP ({remote_url or 'local stdio'})")

    if api_key and remote_url:
        zshrc = Path.home() / ".zshrc"
        bashrc = Path.home() / ".bashrc"
        rc_path = zshrc if zshrc.exists() else bashrc
        rc_text = rc_path.read_text() if rc_path.exists() else ""
        if "ARGUS_API_KEY" not in rc_text:
            with rc_path.open("a") as f:
                f.write(f"\n# Argus MCP bearer token\nexport ARGUS_API_KEY={api_key}\n")
            click.echo(f"  Added ARGUS_API_KEY to {rc_path.name} (run: source ~/{rc_path.name})")
        else:
            click.echo(f"  ARGUS_API_KEY already in {rc_path.name}")


@click.command(name="init")
@click.option("--global", "global_", is_flag=True, help="Add to ~/.claude.json (all projects, Claude Code only)")
@click.option("--client", default="all", type=click.Choice(["all", "claude", "opencode", "gemini", "codex"]),
              help="Target client (default: all)")
@click.option("--url", "remote_url", default=None, envvar="ARGUS_REMOTE_URL",
              help="Remote Argus server URL (e.g. http://100.x.x.x:8271). "
                   "Also reads ARGUS_REMOTE_URL env var. If set, generates remote config instead of local stdio.")
@click.option("--key", "api_key", default=None, envvar="ARGUS_API_KEY",
              help="API key for remote server. Also reads ARGUS_API_KEY env var.")
@click.option("--transport", "-t", default="streamable-http", type=click.Choice(["sse", "streamable-http"]),
              help="Transport for remote config (default: streamable-http)")
def mcp_init(global_, client, remote_url, api_key, transport):
    """Add Argus MCP server config to this project or globally.

    By default writes a local stdio config to .mcp.json (Claude Code, OpenCode, Cursor).
    Pass --url (or set ARGUS_REMOTE_URL) to generate a remote config instead.

    \b
    Examples:
      argus mcp init                                    # local stdio
      argus mcp init --url http://argus.local:8271      # remote streamable-http
      argus mcp init --url http://argus.local:8271 -t sse # remote sse
      argus mcp init --client gemini                    # print gemini mcp add command only
    """
    entry, opencode_entry, mode = _build_entry(remote_url, api_key, transport)

    write_json = client in ("all", "claude", "opencode")

    if write_json:
        paths = []
        if client in ("all", "claude"):
            if global_:
                paths.append(Path.home() / ".claude.json")
                paths.append(Path.home() / ".cursor" / "mcp.json")
                if sys.platform == "darwin":
                    paths.append(Path.home() / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json")
                else:
                    paths.append(Path.home() / ".config" / "Claude" / "claude_desktop_config.json")
                scope_name = "global"
            else:
                paths.append(Path(".mcp.json"))
                paths.append(Path(".cursor") / "mcp.json")
                scope_name = "project"
        else:
            scope_name = "global" if global_ else "project"

        updated = _write_claude_cursor_config(paths, entry, mode)
        if updated:
            click.echo(f"Updated argus MCP ({scope_name} {mode}):")
            for p in updated:
                click.echo(f"  - {p}")
        else:
            click.echo(f"No configuration files updated for {client}.")

    if client in ("all", "opencode"):
        opencode_path = (
            Path.home() / ".config" / "opencode" / "config.json"
            if global_
            else Path(".opencode") / "opencode.json"
        )
        _write_opencode_config(opencode_path, opencode_entry, mode, global_)

    if client in ("all", "gemini"):
        _print_gemini_command(remote_url, api_key, transport)

    if client in ("all", "codex"):
        _write_codex_config(remote_url, api_key, transport)

    if client == "all":
        click.echo("\nRestart your AI client to connect.")
