const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const test = require("node:test");
const vm = require("node:vm");
const { forecasts, nextLane } = require("../browser/drive.js");

test("graphics diagnostics retain short context losses between polls without changing recovery", () => {
  const document = new EventTarget();
  const window = { pilot: { distance: 400001, inputStarted: 5 } };
  const context = { window, top: window, document, EventTarget, performance,
    location: { hostname: "keifurukawafunnych.com" } };
  vm.runInNewContext(readFileSync(require.resolve("../browser/diagnostics.js"), "utf8"), context);
  assert.equal(window.readGraphics().lost, null);
  let lost = false;
  const canvas = { id: "cv", width: 800, height: 600, isConnected: true };
  const renderer = { domElement: canvas, isWebGLRenderer: true,
    getContext: () => ({ isContextLost: () => lost, drawingBufferWidth: lost ? 0 : 800,
      drawingBufferHeight: lost ? 0 : 600 }), info: { render: { frame: 120 } } };
  window.__THREE_DEVTOOLS__.dispatchEvent(Object.assign(new Event("observe"), { detail: renderer }));
  assert.equal(window.readGraphics().frame, 120);
  for (const type of ["webglcontextlost", "webglcontextrestored"]) {
    const event = new Event(type, { cancelable: true });
    document.id = "other";
    document.dispatchEvent(event);
    document.id = "cv";
    lost = !lost;
    assert.equal(document.dispatchEvent(event), true);
  }
  const sample = window.readGraphics();
  assert.deepEqual(Array.from(sample.events, e => [e.type, e.distance, e.lost, e.buffer[0]]),
    [["webglcontextlost", 400001, true, 0], ["webglcontextrestored", 400001, false, 800]]);
  assert.equal(sample.lost, false);
  assert.equal(window.readGraphics().events.length, 0);
});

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

test("recover from the 315,779 m trace without a keyup before the first car", () => {
  const turn = require("../docs/315779/trace.json").slice(-46);
  const start = turn[0][4][0].first;
  function view([distance, x, , , [row]]) {
    return { distance, x, cars: [
      { x: -3.5, z: row.first * 155 },
      { x: 0, z: row.last * 151.5 },
    ] };
  }
  const { window, frame, events, tick } = steeringFixture(null, view(turn[0]), true);
  let target = 0.35;
  let pressed = false;
  window.addEventListener("keydown", e => { if (e.code === "ArrowRight") pressed = true; });
  window.addEventListener("keyup", e => { if (e.code === "ArrowRight") pressed = false; });
  for (let i = 1; i < turn.length; i++) {
    const next = view(turn[i]);
    if (window.pilot.retries) {
      if (pressed) target += 21 / 120;
      next.x = frame.x + (target - frame.x) * 28 / 120;
    }
    Object.assign(frame, next);
    tick(10 + 1000 * (start - turn[i][4][0].first));
  }
  const { retries, resumed, moves, recoveries } = window.pilot;
  assert.equal(retries, 1);
  assert.equal(resumed, 1);
  assert.equal(moves, 1);
  assert.equal(recoveries[0].reason, "stalled");
  assert.equal(recoveries[0].distance, 315724);
  assert.equal(recoveries[1].type, "resumed");
  assert.ok(Math.abs(frame.x - 3.15) < 0.20);
  assert.deepEqual(events.at(-1), ["keyup", "ArrowRight"]);
  assert.equal(window.pilot.samples.length, 0);
});

test("unexpected left key release is repaired on the next frame", () => {
  const { window, events, tick, frame } = steeringFixture(null, {}, true);
  window.dispatchEvent(Object.assign(new Event("keyup"), { code: "ArrowLeft" }));
  tick(18);
  assert.deepEqual(events.at(-1), ["keydown", "ArrowLeft"]);
  assert.equal(window.pilot.recoveries[0].reason, "unexpected-keyup");
  frame.x = -0.7;
  tick(50);
  frame.x = -2.6;
  tick(160);
  tick(350);
  assert.equal(window.pilot.retries, 1);
  assert.equal(window.pilot.resumed, 1);
  assert.equal(window.pilot.samples.length, 0);
});

test("normal movement, frozen frames and unrelated keyup do not cause retries", () => {
  const { window, frame, tick } = steeringFixture(null);
  window.dispatchEvent(Object.assign(new Event("keyup"), { code: "ArrowRight" }));
  tick(1000);
  for (let i = 1; i <= 20; i++) {
    frame.distance = i;
    frame.x = -i * 0.16;
    tick(1000 + i * 8);
  }
  tick(1400);
  assert.equal(window.pilot.retries, 0);
  assert.equal(window.pilot.samples.length, 1);
});

test("a permanent stall has a bounded retry count", () => {
  const { window, frame, tick } = steeringFixture(null);
  for (let i = 1; i <= 60; i++) {
    frame.distance = i;
    tick(10 + i * 8);
  }
  assert.equal(window.pilot.retries, 3);
  assert.equal(window.pilot.resumed, 0);
});

test("an input loss at collision never restarts steering", () => {
  const { window, frame, tick } = steeringFixture(null);
  window.dispatchEvent(Object.assign(new Event("keyup"), { code: "ArrowLeft" }));
  frame.crashed = true;
  tick();
  assert.equal(window.pilot.retries, 0);
  assert.equal(window.pilot.reason, "collision");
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
