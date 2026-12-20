// Observe the renderer the game already created. Never request a new context.
if (window === top && location.hostname === "keifurukawafunnych.com") {
  window.__THREE_DEVTOOLS__ ??= new EventTarget();
  let renderer;
  const events = [];

  function sample() {
    const pilot = window.pilot;
    const now = performance.now();
    const canvas = renderer?.domElement;
    const gl = renderer?.getContext?.();
    const info = renderer?.info;
    return {
      distance: pilot?.distance ?? 0,
      ms: pilot?.inputStarted == null ? null : Math.round(now - pilot.inputStarted),
      navigationMs: Math.round(now),
      visibility: document.visibilityState,
      lost: gl?.isContextLost() ?? null,
      buffer: gl ? [gl.drawingBufferWidth, gl.drawingBufferHeight] : null,
      connected: canvas?.isConnected ?? false,
      canvas: canvas ? [canvas.width, canvas.height] : null,
      frame: info?.render?.frame, calls: info?.render?.calls, triangles: info?.render?.triangles,
      textures: info?.memory?.textures, geometries: info?.memory?.geometries,
    };
  }

  window.__THREE_DEVTOOLS__.addEventListener("observe", ({ detail }) => {
    if (detail?.isWebGLRenderer && detail.domElement?.id === "cv") {
      renderer = detail;
      events.push({ type: "renderer", ...sample() });
    }
  });
  for (const type of ["webglcontextlost", "webglcontextrestored", "webglcontextcreationerror"]) {
    document.addEventListener(type, event => {
      if (event.target.id === "cv") {
        events.push({ type, ...sample(), message: event.statusMessage || "" });
      }
    }, { capture: true, passive: true });
  }
  window.readGraphics = () => ({ ...sample(), events: events.splice(0) });
}
