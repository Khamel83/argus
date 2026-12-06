"""Offline runtime-manifest admission behavior."""

import hashlib
import json
import os
import tomllib
from pathlib import Path

from click.testing import CliRunner


def _browser_contract(browser_root) -> dict[str, str]:
    from argus.runtime_manifest import installed_playwright_browser_contract

    contract = installed_playwright_browser_contract()
    browser_dir = browser_root / f"chromium_headless_shell-{contract['revision']}"
    executable = browser_dir / "chrome-headless-shell-linux64" / "chrome-headless-shell"
    executable.parent.mkdir(parents=True)
    executable.write_text(
        f"#!/bin/sh\necho 'HeadlessChrome {contract['browser_version']}'\n",
        encoding="utf-8",
    )
    executable.chmod(0o755)
    return {
        **contract,
        "browser_root": os.fspath(browser_root),
        "executable_sha256": hashlib.sha256(executable.read_bytes()).hexdigest(),
    }


def _manifest(lock_path, browser_root=None) -> dict[str, object]:
    lock_path.write_bytes(b"frozen lock contents\n")
    if browser_root is None:
        browser_root = lock_path.parent / "ms-playwright"
    return {
        "source_revision": "f9aa1adaa219c80aef209b7e9b994333b37c3adc",
        "package_version": "1.6.2",
        "schema": {"minimum": 1, "maximum": 1},
        "lock_file": lock_path.name,
        "lock_sha256": hashlib.sha256(lock_path.read_bytes()).hexdigest(),
        "capabilities": {
            "http_api": True,
            "mcp": True,
            "trafilatura": True,
            "playwright_browser": True,
            "crawl4ai": False,
            "obscura": False,
        },
        "browser": _browser_contract(browser_root),
    }


def test_release_version_is_current_without_rewriting_historical_manifest_fixture(
    tmp_path,
):
    from argus import __version__

    with (Path(__file__).resolve().parents[1] / "pyproject.toml").open("rb") as source:
        assert __version__ == tomllib.load(source)["project"]["version"]
    assert _manifest(tmp_path / "uv.lock")["package_version"] == "1.6.2"


def test_image_admission_accepts_a_complete_baked_manifest(tmp_path):
    from argus.runtime_manifest import admit_runtime_manifest

    manifest_path = tmp_path / "runtime-manifest.json"
    manifest_path.write_text(
        json.dumps(_manifest(tmp_path / "uv.lock")),
        encoding="utf-8",
    )

    admitted = admit_runtime_manifest(manifest_path, package_version="1.6.2")

    assert admitted["source_revision"] == "f9aa1adaa219c80aef209b7e9b994333b37c3adc"
    assert admitted["capabilities"]["playwright_browser"] is True
    assert admitted["browser"]["revision"]


def test_image_admission_rejects_missing_matched_headless_shell(tmp_path):
    from argus.runtime_manifest import RuntimeManifestError, admit_runtime_manifest

    lock_path = tmp_path / "uv.lock"
    manifest = _manifest(lock_path)
    browser_root = tmp_path / "ms-playwright"
    for executable_name in ("chrome-headless-shell", "headless_shell"):
        for executable in browser_root.rglob(executable_name):
            executable.unlink()
    manifest_path = tmp_path / "runtime-manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    try:
        admit_runtime_manifest(manifest_path, package_version="1.6.2")
    except RuntimeManifestError as error:
        assert "headless shell" in str(error).lower()
    else:
        raise AssertionError("production admission must reject a missing browser")


def test_image_admission_rejects_playwright_browser_revision_drift(tmp_path):
    from argus.runtime_manifest import RuntimeManifestError, admit_runtime_manifest

    lock_path = tmp_path / "uv.lock"
    manifest = _manifest(lock_path)
    manifest["browser"]["revision"] = "wrong"
    manifest_path = tmp_path / "runtime-manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    try:
        admit_runtime_manifest(manifest_path, package_version="1.6.2")
    except RuntimeManifestError as error:
        assert "browser contract" in str(error).lower()
    else:
        raise AssertionError("production admission must reject browser revision drift")


def test_image_admission_rejects_tampered_browser_binary(tmp_path):
    from argus.runtime_manifest import RuntimeManifestError, admit_runtime_manifest

    lock_path = tmp_path / "uv.lock"
    manifest = _manifest(lock_path)
    executable = next(
        (tmp_path / "ms-playwright").rglob("chrome-headless-shell")
    )
    executable.write_text("#!/bin/sh\necho 'forged browser'\n", encoding="utf-8")
    manifest_path = tmp_path / "runtime-manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    try:
        admit_runtime_manifest(manifest_path, package_version="1.6.2")
    except RuntimeManifestError as error:
        assert "identity" in str(error).lower()
    else:
        raise AssertionError("production admission must reject a changed browser binary")


def test_missing_browser_status_preserves_declared_degraded_capability(tmp_path):
    from argus.runtime_manifest import inspect_playwright_browser_capability

    lock_path = tmp_path / "uv.lock"
    manifest = _manifest(lock_path)
    for executable_name in ("chrome-headless-shell", "headless_shell"):
        for executable in (tmp_path / "ms-playwright").rglob(executable_name):
            executable.unlink()
    manifest_path = tmp_path / "runtime-manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    status = inspect_playwright_browser_capability(manifest_path)

    assert status["declared"] is True
    assert status["available"] is False
    assert status["degraded_reason"] == "browser_artifact_unavailable"


def test_production_image_admission_rejects_a_local_revision_marker(tmp_path):
    from argus.runtime_manifest import RuntimeManifestError, admit_runtime_manifest

    manifest_path = tmp_path / "runtime-manifest.json"
    manifest = _manifest(tmp_path / "uv.lock")
    manifest["source_revision"] = "local-compose-build"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    try:
        admit_runtime_manifest(manifest_path, package_version="1.6.2")
    except RuntimeManifestError as error:
        assert "full commit" in str(error).lower()
    else:
        raise AssertionError("production admission must reject a development revision")


def test_development_image_validation_is_explicit_and_not_production_admission(tmp_path):
    from argus import __version__
    from argus.cli.main import cli

    manifest_path = tmp_path / "runtime-manifest.json"
    manifest = _manifest(tmp_path / "uv.lock")
    manifest["source_revision"] = "local-compose-build"
    # The shared helper intentionally preserves the historical 1.6.2
    # attestation; this live CLI invocation must match the current package.
    manifest["package_version"] = __version__
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    result = CliRunner().invoke(
        cli,
        [
            "image-admission",
            "--manifest",
            str(manifest_path),
            "--allow-development-revision",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "development-validated" in result.output
    assert "production-admitted" not in result.output


def test_image_admission_rejects_missing_required_artifact(tmp_path):
    from argus.runtime_manifest import RuntimeManifestError, admit_runtime_manifest

    missing = tmp_path / "runtime-manifest.json"

    try:
        admit_runtime_manifest(missing, package_version="1.6.2")
    except RuntimeManifestError as error:
        assert "missing" in str(error).lower()
    else:
        raise AssertionError("admission must reject a missing runtime manifest")


def test_image_admission_command_fails_when_package_identity_drifts(tmp_path):
    from argus.cli.main import cli

    manifest_path = tmp_path / "runtime-manifest.json"
    manifest = _manifest(tmp_path / "uv.lock")
    manifest["package_version"] = "0.0.0"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    result = CliRunner().invoke(cli, ["image-admission", "--manifest", str(manifest_path)])

    assert result.exit_code != 0
    assert "package version" in result.output.lower()


def test_image_admission_rejects_a_tampered_baked_lock(tmp_path):
    from argus.runtime_manifest import RuntimeManifestError, admit_runtime_manifest

    lock_path = tmp_path / "uv.lock"
    manifest_path = tmp_path / "runtime-manifest.json"
    manifest_path.write_text(json.dumps(_manifest(lock_path)), encoding="utf-8")
    lock_path.write_bytes(b"mutable dependency drift\n")

    try:
        admit_runtime_manifest(manifest_path, package_version="1.6.2")
    except RuntimeManifestError as error:
        assert "lock" in str(error).lower()
    else:
        raise AssertionError("admission must reject a lock artifact that changed after baking")


def test_image_admission_rejects_capability_claims_that_drift(tmp_path):
    from argus.runtime_manifest import RuntimeManifestError, admit_runtime_manifest

    lock_path = tmp_path / "uv.lock"
    manifest_path = tmp_path / "runtime-manifest.json"
    manifest = _manifest(lock_path)
    manifest["capabilities"]["mcp"] = False
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    try:
        admit_runtime_manifest(manifest_path, package_version="1.6.2")
    except RuntimeManifestError as error:
        assert "capabilit" in str(error).lower()
    else:
        raise AssertionError("admission must reject false runtime capability claims")


def _versioned_release_manifest(tmp_path):
    """Build a manifest that carries the release and schema evidence contract."""
    from argus.contracts.identity import SchemaIdentity

    lock_path = tmp_path / "uv.lock"
    manifest = _manifest(lock_path)
    descriptor_path = tmp_path / "release-descriptor.json"
    descriptor_path.write_text('{"descriptor_version": 1}\n', encoding="utf-8")
    schema_identity = SchemaIdentity(
        schema_head="0011_extraction_spend_scope",
        migration_chain_sha256="a" * 64,
        canonical_postgresql_schema_sha256="b" * 64,
        schema_contract_format="argus-schema-contract-v1",
    )
    schema_contract = {
        "format_version": 1,
        **schema_identity.as_dict(),
        "schema_id": schema_identity.identity_id,
    }
    schema_path = tmp_path / "schema-contract.json"
    schema_path.write_text(
        json.dumps(schema_contract, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest.update(
        {
            "manifest_version": 2,
            "release_descriptor_file": descriptor_path.name,
            "release_descriptor_digest": hashlib.sha256(
                descriptor_path.read_bytes()
            ).hexdigest(),
            "schema_contract_file": schema_path.name,
            "schema_contract_sha256": hashlib.sha256(
                schema_path.read_bytes()
            ).hexdigest(),
            "schema_identity": schema_identity.as_dict(),
            **schema_identity.as_dict(),
            "schema_id": schema_identity.identity_id,
        }
    )
    return manifest, descriptor_path, schema_path


def test_image_admission_accepts_release_and_schema_identity(tmp_path):
    from argus.runtime_manifest import admit_runtime_manifest

    manifest, _, _ = _versioned_release_manifest(tmp_path)
    manifest_path = tmp_path / "runtime-manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    admitted = admit_runtime_manifest(manifest_path, package_version="1.6.2")

    assert admitted["manifest_version"] == 2
    assert admitted["schema_identity"]["schema_head"] == "0011_extraction_spend_scope"


def test_image_admission_rejects_release_manifest_without_schema_identity(tmp_path):
    from argus.runtime_manifest import RuntimeManifestError, admit_runtime_manifest

    manifest, _, _ = _versioned_release_manifest(tmp_path)
    del manifest["schema_identity"]
    manifest_path = tmp_path / "runtime-manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    try:
        admit_runtime_manifest(manifest_path, package_version="1.6.2")
    except RuntimeManifestError as error:
        assert "schema identity" in str(error).lower()
    else:
        raise AssertionError("release admission must require schema identity")


def test_image_admission_rejects_tampered_release_descriptor(tmp_path):
    from argus.runtime_manifest import RuntimeManifestError, admit_runtime_manifest

    manifest, descriptor_path, _ = _versioned_release_manifest(tmp_path)
    descriptor_path.write_text('{"descriptor_version": 2}\n', encoding="utf-8")
    manifest_path = tmp_path / "runtime-manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    try:
        admit_runtime_manifest(manifest_path, package_version="1.6.2")
    except RuntimeManifestError as error:
        assert "descriptor" in str(error).lower()
    else:
        raise AssertionError("release admission must reject descriptor drift")
