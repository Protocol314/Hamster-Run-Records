// Read the scene announced by Three.js to the inspector.
if (window === top && location.hostname === "keifurukawafunnych.com") {
  localStorage.setItem("bakusou-hamster:sound", "false");
  localStorage.setItem("bakusou-hamster:bgm", "false");
  const scenes = [];
  window.__THREE_DEVTOOLS__ ??= new EventTarget();
  window.__THREE_DEVTOOLS__.addEventListener("observe", ({ detail }) => {
    if (detail.isScene) scenes.push(detail);
  });

  window.readHighway = () => {
    const isCar = o => o.isGroup && Array.isArray(o.userData.det) && "lod" in o.userData;
    const road = scenes.find(s => s.children.some(isCar));
    const hamster = road?.children.find(o => o.isGroup && o.scale.x > 1 && o.rotation.y > 3);
    // A retry removes the old cars before drawing the new scene.
    if (!hamster) return null;
    const counter = document.querySelector("#dist");
    return () => ({
      x: hamster.position.x,
      crashed: hamster.position.y > 0.001,
      distance: parseInt(counter.textContent.replaceAll(",", ""), 10),
      cars: road.children.filter(o => o.visible && isCar(o))
        .map(o => ({ x: o.position.x, z: -o.position.z })),
    });
  };
}
