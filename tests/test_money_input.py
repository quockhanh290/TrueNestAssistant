"""Browser-independent checks for the shared money control formatter."""
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FORMS = ROOT / "webapp" / "static" / "v2" / "forms.js"


def run_money_cases():
    script = """
const vm = require('vm');
const fs = require('fs');
const window = {TrueNestUI: {ICON: {}, esc: String}, TrueNestAPI: {}, TrueNestApp: {}, TrueNestPlatform: {}};
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), {window});
const F = window.TrueNestForms;
function input(value, caret) {
  return {value, selectionStart: caret, setSelectionRange(a, b) { this.selectionStart=a; this.selectionEnd=b; }};
}
function format(value, caret) { let x=input(value, caret); return F.moneyFormatInput(x); }
console.log(JSON.stringify({
  typed: format('36000000', 8),
  dottedPaste: format('36.000.000', 10),
  commaPaste: format('36,000,000', 10),
  middleInsert: format('369.000.000', 3),
  middleDelete: format('36.00.000', 4),
  sent: F.moneyParse('36.000.000').value,
  letters: format('36tr000', 6),
  smallHint: F.moneyParse('14').value
}));
"""
    return json.loads(subprocess.check_output(["node", "-e", script, str(FORMS)], text=True))


def test_money_formatter_is_numeric_grouped_and_caret_stable():
    got = run_money_cases()
    assert got["typed"] == {"value": "36.000.000", "digits": "36000000", "caret": 10}
    assert got["dottedPaste"]["value"] == "36.000.000"
    assert got["commaPaste"]["value"] == "36.000.000"
    assert got["middleInsert"] == {"value": "369.000.000", "digits": "369000000", "caret": 3}
    assert got["middleDelete"] == {"value": "3.600.000", "digits": "3600000", "caret": 4}
    assert got["sent"] == "36000000"
    assert got["letters"]["digits"] == "36000"
    assert got["smallHint"] == "14"


def test_all_money_fields_use_numeric_keyboard_and_no_repeated_helper():
    source = FORMS.read_text(encoding="utf-8")
    assert "f.type === 'money' ? 'decimal'" in source
    assert 'pattern="[0-9.,]*" data-money' in source
    assert "if (!isFinite(m.n) || m.n >= 1000) return '';" in source
