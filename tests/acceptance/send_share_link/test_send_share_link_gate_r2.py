"""SENDLINK acceptance, added by the gate in round 2 (NEW, rule G1: reproduces
a product bug measured on the round 2 hand-in).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename or skip anything here;
only the gate removes the xfail mark once the product is fixed.
"""
import json
import os
import shutil
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
LISTINGS_JS = os.path.join(ROOT, "webapp", "static", "v2", "pages-listings.js")

# Runs the real shareLink of pages-listings.js (cut from its file, so it sees
# only what its own closure and the page globals give it) with no url, as the
# reply of POST /api/share has when there is no public address (B5, B8).
NODE = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[1], 'utf8');
const start = src.indexOf('function shareLink(');
const end = src.indexOf('function shareListing(', start);
const fn = src.slice(start, end);
const copied = [];
const PF = { openTelegramShare: () => false, copyText: (t) => { copied.push(t); return true; } };
const UI = { toast: (t) => copied.push('toast:' + t) };
const navigator = { clipboard: { writeText: (t) => { copied.push(t); return Promise.resolve(); } } };
let error = null;
try {
  const shareLink = new Function('PF', 'UI', 'navigator', fn + '; return shareLink;')(PF, UI, navigator);
  shareLink(null, 'MSG-TEXT');
} catch (e) { error = String(e); }
setTimeout(() => console.log(JSON.stringify({ error, copied })), 20);
"""


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_listing_share_without_public_address_copies_the_message():
    out = subprocess.run(["node", "-e", NODE, LISTINGS_JS], capture_output=True,
                         text=True, encoding="utf-8", check=True).stdout
    got = json.loads(out.strip().splitlines()[-1])
    assert got["error"] is None, got["error"]
    assert "MSG-TEXT" in got["copied"], got
