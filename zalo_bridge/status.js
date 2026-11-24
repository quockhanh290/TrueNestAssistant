"use strict";

const { scrub } = require("./session.js");

const STATES = new Set([
  "connecting",
  "connected",
  "retrying",
  "unpaired",
  "lost",
  "verify",
  "kicked",
]);

function createStatus({ path, now, fs }) {
  let current = null;

  try {
    const stored = JSON.parse(fs.readFileSync(path, "utf8"));
    if (stored && STATES.has(stored.state)) {
      current = {
        v: 1,
        state: stored.state,
        since: stored.since,
        updated_at: stored.updated_at,
        code: stored.code === null || stored.code === undefined ? null : String(stored.code),
        tag: stored.tag === null || stored.tag === undefined ? null : scrub(stored.tag),
      };
    }
  } catch { /* a missing or invalid old status starts empty */ }

  function write() {
    const tmp = `${path}.tmp`;
    try {
      fs.writeFileSync(tmp, JSON.stringify(current), { mode: 0o600 });
      fs.chmodSync(tmp, 0o600);
      fs.renameSync(tmp, path);
      fs.chmodSync(path, 0o600);
    } catch { /* status persistence is best-effort */ }
  }

  function set(state, extra = {}) {
    if (!STATES.has(state)) throw new Error(`unknown bridge state: ${state}`);
    const seconds = Math.floor(now() / 1000);
    const sameState = current && current.state === state;
    current = {
      v: 1,
      state,
      since: sameState ? current.since : seconds,
      updated_at: seconds,
      code: extra.code === null || extra.code === undefined ? null : String(extra.code),
      tag: extra.tag === null || extra.tag === undefined ? null : scrub(extra.tag),
    };
    ownState = true;
    write();
  }

  let ownState = false;   // beat() only refreshes a state this process wrote (an old file must keep aging)

  function beat() {
    if (!current || !ownState) return;
    current = { ...current, updated_at: Math.floor(now() / 1000) };
    write();
  }

  function snapshot() {
    return current ? { ...current } : null;
  }

  return { set, beat, snapshot };
}

module.exports = { createStatus };
