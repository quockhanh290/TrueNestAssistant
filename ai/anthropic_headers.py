"""AIWS 29/11: the one place that builds the headers of every Anthropic call.

A key that is not scoped to a workspace is refused with 400 unless the request carries
``anthropic-workspace-id``.  The id comes from ``ANTHROPIC_WORKSPACE_ID`` (start-all.ps1 fills it from
``anthropic_workspace.txt`` on Windows; the VPS env file sets it).  Unset or blank: no header, old behaviour.
The id is not a secret, but the key never goes anywhere except ``x-api-key``.
"""
import os


def anthropic_headers(key, version):
    headers = {"content-type": "application/json", "x-api-key": key,
               "anthropic-version": version}
    workspace = os.environ.get("ANTHROPIC_WORKSPACE_ID", "").strip()
    if workspace:
        headers["anthropic-workspace-id"] = workspace
    return headers
