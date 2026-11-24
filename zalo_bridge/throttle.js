"use strict";

function createSendQueue({
  minGapMs = 2000,
  perMinute = 20,
  now = Date.now,
  sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms)),
} = {}) {
  let tail = Promise.resolve();
  let queued = 0;
  let lastStart = null;
  const starts = [];

  async function waitForSlot() {
    while (true) {
      const at = now();
      while (starts.length && starts[0] <= at - 60000) starts.shift();
      const gapWait = lastStart === null ? 0 : Math.max(0, lastStart + minGapMs - at);
      const rateWait = starts.length < perMinute ? 0 : Math.max(0, starts[0] + 60000 - at);
      const waitMs = Math.max(gapWait, rateWait);
      if (waitMs <= 0) return;
      await sleep(waitMs);
    }
  }

  function enqueue(fn) {
    queued += 1;
    const run = tail.then(async () => {
      try {
        await waitForSlot();
        const started = now();
        lastStart = started;
        starts.push(started);
        return await fn();
      } finally {
        queued -= 1;
      }
    });
    tail = run.catch(() => {});
    return run;
  }

  return { enqueue, pending: () => queued };
}

module.exports = { createSendQueue };
