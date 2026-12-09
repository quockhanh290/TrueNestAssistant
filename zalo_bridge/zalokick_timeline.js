// ZALOKICK 09/12: dung lai chuoi su co (dong ho gia) va in ra dong thoi gian trang thai cau + so lan thu lai.
// Chay: node zalo_bridge/zalokick_timeline.js <incident|flap|blip> <epoch_goc_giay>
"use strict";
const EventEmitter = require("node:events");
const { createStatus } = require("./status.js");
const { watchListener } = require("./session.js");

const scenario = process.argv[2];
const base = Number(process.argv[3] || 1000000);
let clock = 0;                       // ms ke tu luc bat dau kich ban
const files = new Map();
const fakeFs = {
  readFileSync: (p) => { if (!files.has(p)) throw new Error("ENOENT"); return files.get(p); },
  writeFileSync: (p, d) => files.set(p, d),
  chmodSync: () => {},
  renameSync: (a, b) => { files.set(b, files.get(a)); files.delete(a); },
};
const status = createStatus({ path: "status.json", now: () => (base * 1000) + clock, fs: fakeFs });

class L extends EventEmitter {
  constructor() { super(); this.starts = 0; this.stops = 0; }
  start() { this.starts += 1; }
  stop() { this.stops += 1; }
}
const api = { listener: new L() };
const timers = [];
const timeline = [];
let deadAt = null;
function snap() { timeline.push({ t: clock / 1000, status: status.snapshot() }); }

watchListener(api, {
  log: () => {},
  onState: (s, code, tag) => {
    status.set(s, { code, tag });
    if ((s === "kicked" || s === "lost") && deadAt === null) deadAt = clock / 1000;
    snap();
  },
  setTimer: (fn, ms) => timers.push({ at: clock + ms, fn }),
  now: () => clock,
  onDead: () => {},
});

function advance(to) {
  clock = to;
  for (const t of timers.filter((x) => x.at <= to && !x.done)) { t.done = true; t.fn(); }
}
const END = 40 * 60 * 1000;
let startsAtDead = null;
if (scenario === "incident" || scenario === "flap") {
  api.listener.emit("connected");
  if (scenario === "incident") api.listener.emit("disconnected", 3003, "");
  for (let t = 5000; t <= END; t += 5000) {
    advance(t);
    api.listener.emit("connected");
    api.listener.emit("disconnected", 1006, "");
    api.listener.emit("closed", 1006, "");
    if (deadAt !== null && startsAtDead === null) startsAtDead = api.listener.starts;
  }
} else if (scenario === "blip") {
  // mot lan mat mang that: 1006 mot lan, noi lai, roi giu ket noi on dinh 40 phut
  api.listener.emit("connected");
  advance(60000);
  api.listener.emit("disconnected", 1006, "");
  advance(65000);
  api.listener.emit("connected");
  advance(END);
}
console.log(JSON.stringify({
  base, timeline, deadAt, starts: api.listener.starts, startsAtDead, stops: api.listener.stops,
  pendingTimers: timers.filter((x) => !x.done).length,
}));
