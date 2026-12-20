const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const test = require("node:test");
const vm = require("node:vm");
const { forecasts, nextLane } = require("../browser/drive.js");

test("estimate arrival time using the speed of each lane", () => {
  const rows = forecasts({
    cars: [{ x: -3.3, z: 155 }, { x: 3.8, z: 148 }],
    distance: 20000,
  });
  assert.deepEqual(rows, [{ first: 1, last: 1, free: [1] }]);
});

test("wait until both vehicles in a staggered pair have cleared", () => {
  const frame = {
    cars: [{ x: 0, z: -14 }, { x: 3.5, z: 6 }, { x: -3.5, z: 60 }],
    distance: 20000,
  };
  const rows = forecasts(frame);
  assert.deepEqual(rows.map(r => r.free), [[0], [1, 2]]);
  assert.equal(nextLane(rows, 0), 0);
  frame.cars[1].z = -11;
  assert.equal(nextLane(forecasts(frame), 0), 1);
});

test("cross early when only the opposite outside lane is open", () => {
  // Last approach from the first short-range run, rounded for the regression test.
  const rows = [{ first: 0.33, last: 0.35, free: [0] }];
  assert.equal(nextLane(rows, 2, true), 2);
  assert.equal(nextLane(rows, 2, false), 0);
});

test("use the following gap to break a tie", () => {
  for (const side of [0, 2]) {
    const rows = [{ free: [0, 2] }, { free: [side] }];
    assert.equal(nextLane(rows, 1), side);
  }
});

test("stay put on an empty road or when committed to a safe lane", () => {
  assert.equal(nextLane([], 2), 2);
  assert.equal(nextLane([{ free: [0, 1] }, { free: [2] }], 0), 0);
});

// Use an isolated event target to test the key lifecycle without opening the game.
function steeringFixture(goal = 100, initialFrame = {}, diagnostics = false) {
  const events = [];
  const window = new EventTarget();
  for (const key of ["keydown", "keyup"]) {
    window.addEventListener(key, e => events.push([e.type, e.code]));
  }
  const frame = { x: 0, distance: 0, cars: [{ x: 0, z: 70 }], ...initialFrame };
  window.readHighway = () => () => frame;
  let step;
  const context = {
    window,
    performance,
    document: new EventTarget(),
    requestAnimationFrame: callback => { step = callback; },
    KeyboardEvent: class extends Event {
      constructor(type, options) {
        super(type);
        this.code = options.code;
      }
    },
  };
  vm.runInNewContext(readFileSync(require.resolve("../browser/drive.js"), "utf8"), context);
  context.drive({ policy: { lead: 0.6, speed: 21 }, goal, baseline: false, diagnostics });
  step(10);
  return { window, frame, events, tick: (time = 30) => step(time) };
}

test("reproduce the 315,779 m stall with the recorded positions and an open right lane", () => {
  // A controlled input loss demonstrates one way to obtain the stale held flag.
  // The historical trace cannot tell which event actually occurred.
  const turn = require("../docs/315779/trace.json").slice(-46);
  const start = turn[0][4][0].first;
  function view([distance, x, , , [row]]) {
    return { distance, x, cars: [
      { x: -3.5, z: row.first * 155 },
      { x: 0, z: row.last * 151.5 },
    ] };
  }
  const { window, frame, events, tick } = steeringFixture(null, view(turn[0]));
  for (let i = 1; i < turn.length; i++) {
    if (i === 3) window.dispatchEvent(Object.assign(new Event("keyup"), { code: "ArrowRight" }));
    Object.assign(frame, view(turn[i]));
    tick(10 + 1000 * (start - turn[i][4][0].first));
  }
  assert.equal(events.at(-1)[0], "keyup");
  assert.equal(window.pilot.trace.length, turn.length);
  for (const [, , held, target] of window.pilot.trace) {
    assert.equal(held, 1);
    assert.equal(target, 2);
  }
  assert.equal(window.pilot.samples.length, 0);
});

test("release the held arrow at the goal, then stop sending keys", () => {
  const { window, frame, events, tick } = steeringFixture();
  assert.equal(window.pilot.events, undefined);
  frame.distance = 100;
  tick();
  tick();
  assert.equal(window.pilot.done, true);
  assert.deepEqual(events, [
    ["keydown", "ArrowRight"], ["keyup", "ArrowRight"],
    ["keydown", "ArrowLeft"], ["keyup", "ArrowLeft"],
  ]);
});

test("diagnostics only retain recent steering and focus events during play", () => {
  const { window, frame, tick } = steeringFixture(null, {}, true);
  const log = window.pilot.events;
  const count = log.length;
  window.dispatchEvent(Object.assign(new Event("keydown"), { code: "KeyQ" }));
  assert.equal(log.length, count);
  window.dispatchEvent(new Event("blur"));
  assert.deepEqual(Array.from(log.slice(-3), e => e.type), ["blur", "keyup", "keydown"]);
  for (let i = 0; i < 140; i++) window.dispatchEvent(new Event("focus"));
  assert.equal(log.length, 128);
  frame.crashed = true;
  tick();
  window.dispatchEvent(new Event("focus"));
  assert.equal(log.at(-1).type, "keyup");
});

test("losing focus releases the held key and reports an interrupted run", () => {
  const { window, events, tick } = steeringFixture();
  window.dispatchEvent(new Event("blur"));
  tick();
  assert.match(window.pilot.error, /lost focus/);
  assert.deepEqual(events.at(-1), ["keyup", "ArrowLeft"]);
});

test("unlimited steering continues across blur and 95 km until a collision", () => {
  const { window, frame, events, tick } = steeringFixture(null);
  window.dispatchEvent(new Event("blur"));
  assert.deepEqual(events.at(-1), ["keydown", "ArrowLeft"]);
  for (const distance of [95000, 95059, 100000, 1_000_000]) {
    frame.distance = distance;
    tick();
    assert.equal(window.pilot.done, false);
  }
  frame.crashed = true;
  tick();
  assert.equal(window.pilot.done, true);
  assert.equal(window.pilot.reason, "collision");
  assert.deepEqual(events.at(-1), ["keyup", "ArrowLeft"]);
});
