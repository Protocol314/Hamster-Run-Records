// The outer lanes are slightly inset to shorten crossings.
const centers = [-3.15, 0, 3.15];
const forwardSpeed = distance => Math.min(175, Math.sqrt(125 ** 2 + 1.1 * distance));

function forecasts({ cars, distance }) {
  // Estimate closing speed in metres/second from the HUD and the car's lane.
  const speed = forwardSpeed(distance);
  const arrivals = cars.map(({ x, z }) => {
    const lane = 1 + Math.round(x / 3.5);
    return { lane, time: z / (speed - (20 + 3.5 * lane)) };
  }).filter(c => c.time > -0.35 && c.time < 2.6).sort((a, b) => a.time - b.time);

  // Two vehicles abreast can be staggered by up to 160 ms.
  const rows = [];
  for (const car of arrivals) {
    let row = rows.at(-1);
    if (!row || car.time - row.first > 0.20) {
      row = { first: car.time, free: [0, 1, 2] };
      rows.push(row);
    }
    row.last = car.time;
    row.free = row.free.filter(lane => lane !== car.lane);
  }
  return rows.filter(row => row.last > -0.065);
}

function nextLane(rows, current, baseline) {
  if (!rows.length || (baseline && rows[0].first > 0.21)) return current;
  // Prefer a lane that also works for subsequent rows. Penalize two-lane jumps.
  let cost = [0, 0, 0];
  let choice;
  for (let i = baseline ? 0 : rows.length - 1; i >= 0; --i) {
    const options = rows[i].free;
    if (!options.length) throw Error("Unrecognized traffic pattern");
    const prices = centers.map((_, from) => options.map(to =>
      cost[to] + (from - to) ** 2 + 0.04 * Math.abs(to - 1)));
    cost = prices.map(p => Math.min(...p));
    choice = options[prices[current].indexOf(cost[current])];
  }
  // Avoid reversing course as new cars appear beyond the planning horizon.
  return rows[0].free.includes(current) ? current : choice;
}

// Diagnostics are local, opt-in, and limited to the game tab during play.
function watchInputs(state) {
  const start = performance.now();
  state.inputStarted = start;
  const types = ["keydown", "keyup", "blur", "focus"];
  const arrows = new Set(["ArrowLeft", "ArrowRight", "KeyA", "KeyD"]);
  function record(event) {
    if (event.type.startsWith("key")) {
      if (!arrows.has(event.code) || event.target?.isContentEditable ||
          event.target?.closest?.("input, textarea, select")) return;
    }
    const { distance, trace, events } = state;
    events.push({
      ms: performance.now() - start, distance, type: event.type,
      code: event.code, trusted: event.isTrusted, visibility: document.visibilityState,
      previousHeld: trace.at(-1)?.[2], reason: event.reason, x: event.x,
    });
    if (events.length > 128) events.shift();
  }
  state.events = [];
  state.record = record;
  for (const type of types) window.addEventListener(type, record);
  document.addEventListener("visibilitychange", record);
  return () => {
    for (const type of types) window.removeEventListener(type, record);
    document.removeEventListener("visibilitychange", record);
  };
}

function drive({ policy, goal, baseline, diagnostics = false }) {
  const observe = window.readHighway();
  if (!observe) throw Error("Cannot recognize the road or the hamster");
  const state = window.pilot = {
    policy, goal, baseline, distance: 0, moves: 0, samples: [], trace: [], done: false,
    retries: 0, resumed: 0, recoveries: [],
  };
  const stopWatching = diagnostics ? watchInputs(state) : null;
  let lane = 1, held = 0, move, lastFrame, frameSeconds = 1 / 60;
  function steer(direction) {
    if (direction === held) return;
    function emit(d, type) {
      const code = d < 0 ? "ArrowLeft" : "ArrowRight";
      window.dispatchEvent(new KeyboardEvent(type, { code, key: code, cancelable: true }));
    }
    const previous = held;
    held = direction;
    if (previous) emit(previous, "keyup");
    if (direction) emit(direction, "keydown");
  }
  function onKeyUp(event) {
    if (held && move && event.code === (held > 0 ? "ArrowRight" : "ArrowLeft")) {
      move.interrupted = true;
    }
  }
  function logRecovery(type, frame, reason) {
    if (!diagnostics) return;
    const event = { type, reason, distance: frame.distance, x: frame.x, lane, direction: held,
      move: state.moves, attempt: move.retries };
    state.record(event);
    state.recoveries.push(event);
  }
  function checkProgress(frame) {
    // Use forward travel as the clock so a paused tab cannot trigger a retry.
    const speed = forwardSpeed(frame.distance);
    const advanced = held * (frame.x - move.anchorX);
    if (advanced >= 0.4) {
      if (move.pending) {
        state.resumed++;
        logRecovery("resumed", frame, move.pending);
        move.pending = null;
      }
      move.anchorX = frame.x;
      move.anchorDistance = frame.distance;
    }
    const stalled = frame.distance - move.anchorDistance >= speed * 0.06;
    if ((!move.interrupted && !stalled) || move.retries >= 3) return;
    move.pending = move.interrupted ? "unexpected-keyup" : "stalled";
    move.interrupted = false;
    move.retries++;
    state.retries++;
    logRecovery("repress", frame, move.pending);
    move.anchorX = frame.x;
    move.anchorDistance = frame.distance;
    const direction = held;
    steer(0);
    steer(direction);
  }
  function finish(error) {
    steer(0);
    stopWatching?.();
    window.removeEventListener("blur", onBlur);
    window.removeEventListener("keyup", onKeyUp);
    state.done = true;
    if (error) state.error = String(error);
  }
  function onBlur() {
    if (goal === null) {
      // The game's blur handler clears its own list of keys. Restore a held
      // arrow inside this tab only, without changing the OS keyboard focus.
      const direction = held;
      if (direction && move) {
        move.interrupted = false;
        move.anchorDistance = state.distance;
        move.anchorX = state.trace.at(-1)?.[1] ?? move.anchorX;
        move.blurred = true;
      }
      steer(0);
      steer(direction);
      return;
    }
    finish("The game lost focus. Keep the game window active or run headless.");
  }
  function tick(now) {
    if (state.done) return;
    try {
      const frame = observe();
      if (!Number.isFinite(frame.distance)) throw Error("Missing distance display");
      state.distance = frame.distance;
      if (frame.crashed || (goal !== null && frame.distance >= goal)) {
        state.reason = frame.crashed ? "collision" : "goal";
        finish();
        return;
      }
      if (lastFrame && now - lastFrame < 100) {
        frameSeconds = 0.9 * frameSeconds + 0.1 * (now - lastFrame) / 1000;
      }
      lastFrame = now;
      const rows = forecasts(frame);
      const target = nextLane(rows, lane, baseline);
      if (target !== lane) {
        lane = target;
        const travel = centers[lane] - frame.x;
        move = { start: now, travel: Math.abs(travel), sign: Math.sign(travel),
          anchorX: frame.x, anchorDistance: frame.distance, retries: 0 };
        state.moves++;
        steer(move.sign);
      }
      if (held) {
        // Allow for coasting after release and round to the closest frame.
        const left = held * (centers[lane] - frame.x);
        if (left <= state.policy.lead + frameSeconds * state.policy.speed / 2) {
          steer(0);
          move.release = now;
        } else {
          checkProgress(frame);
        }
      } else if (move && now - move.release >= 135) {
        if (!move.retries && !move.blurred) state.samples.push({
          distance: frame.distance,
          error: (frame.x - centers[lane]) * move.sign,
          elapsed: (move.release - move.start) / 1000,
          travel: move.travel,
        });
        move = null;
      }
      // This is controller intent. It cannot confirm the game's key state.
      state.trace.push([frame.distance, frame.x, held, lane, rows.slice(0, 2)]);
      if (state.trace.length > 90) state.trace.shift();
      requestAnimationFrame(tick);
    } catch (error) {
      finish(error);
    }
  }
  window.addEventListener("blur", onBlur);
  window.addEventListener("keyup", onKeyUp);
  steer(1);
  steer(0);
  requestAnimationFrame(tick);
}

if (typeof module !== "undefined") module.exports = { forecasts, nextLane };
