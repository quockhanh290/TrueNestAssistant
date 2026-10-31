"""Regression tests for code-backed amenity quick-picks in v2 forms."""
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FORMS = ROOT / "webapp/static/v2/forms.js"
PAGES = ROOT / "webapp/static/v2/pages-forms.js"


def test_code_suggestions_are_resolved_when_the_real_form_renders():
    script = r'''
const fs = require('fs'), vm = require('vm');
function node(attrs) {
  return { getAttribute(k) { return attrs[k] == null ? null : attrs[k]; },
    closest(sel) { return sel === '[data-tag-add]' ? this : null; } };
}
function element() {
  let listeners = {}, html = '', body = { innerHTML: '' };
  return { body, listeners,
    set innerHTML(v) { html = v; }, get innerHTML() { return html; },
    querySelector(sel) { if (sel === '[data-banner]') return { innerHTML: '' }; if (sel === '[data-body]') return body; return null; },
    querySelectorAll() { return []; },
    addEventListener(type, fn) { (listeners[type] || (listeners[type] = [])).push(fn); }
  };
}
const window = {
  TrueNestUI: { ICON: {}, esc: s => String(s).replace(/&/g, '&amp;'), sec: s => s, chip: s => s },
  TrueNestAPI: { newKey: () => 'key' },
  TrueNestApp: { current: () => '', refreshChrome() {} },
  TrueNestPlatform: { setClosingConfirm() {}, haptic: { select() {}, tap() {}, error() {}, success() {} } }
};
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), {window});
let saved;
const el = element(), api = window.TrueNestForms.create(
  {el, path: '/amenities', query: {}},
  {sections: [{fields: [{name: 'amenities', label: 'Tiện ích', type: 'tag_list', suggestions: () => [['pool', 'Hồ bơi']]}]}], values: {amenities: []}, mainText: 'Lưu', build: values => (saved = JSON.parse(JSON.stringify(values)), {}), send: () => Promise.resolve({}), renderDone: () => ''}
);
const beforeHtml = el.body.innerHTML;
if (!beforeHtml.includes('data-tag-value="pool"')) throw new Error('missing rendered suggestion');
el.listeners.click.forEach(fn => fn({target: node({'data-tag-add': 'amenities', 'data-tag-value': 'pool'})}));
const afterHtml = el.body.innerHTML;
if (afterHtml.includes('data-tag-value="pool"')) throw new Error('selected suggestion still rendered');
api.buttons().main.onClick();
if (JSON.stringify(saved.amenities) !== JSON.stringify(['pool'])) throw new Error('suggestion did not add code');
console.log(JSON.stringify({beforeHtml, afterHtml, values: saved.amenities}));
'''
    got = json.loads(subprocess.check_output(["node", "-e", script, str(FORMS)], text=True))
    assert 'data-tag-value="pool"' in got['beforeHtml']
    assert 'data-tag-value="pool"' not in got['afterHtml']
    assert got['values'] == ['pool']


def test_listing_add_and_edit_both_use_deferred_amenity_suggestions():
    source = PAGES.read_text(encoding="utf-8")
    assert source.count("name: 'amenities'") == 2
    assert source.count("suggestions: amenitySuggestions") == 2
    assert "suggestions: amenitySuggestions()" not in source
