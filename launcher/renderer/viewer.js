// 3D-Spielervorschau auf Basis von skinview3d (vendor/skinview3d.bundle.js).
// Zeigt Skin, Cape oder Elytra und die Qeekers-Cosmetics inkl. Animationen und Partikeln.
window.QViewer = (function () {
  const DEG = Math.PI / 180;
  let viewer = null;
  let C = null; // three.js-Klassen aus dem vorhandenen Modell
  const state = { skin: null, slim: false, cape: null, elytra: false, cosmetics: [], defs: [], thinCape: true };
  let groups = [];   // { node, spec }
  let meshes = [];   // alle Cosmetic-Meshes (zum Aufräumen)
  let particles = []; let auras = []; let fxRoot = null;
  let last = performance.now(); let time = 0;

  function grabCtors(v) {
    const headMesh = v.playerObject.skin.head.children[0];
    return { Mesh: headMesh.constructor, Box: headMesh.geometry.constructor, Mat: v.playerObject.skin.layer1Material.constructor };
  }

  function create(host, opts = {}) {
    const canvas = document.createElement('canvas');
    host.appendChild(canvas);
    const v = new skinview3d.SkinViewer({
      canvas, width: host.clientWidth || 300, height: host.clientHeight || 400,
      preserveDrawingBuffer: !!opts.snapshots,
    });
    v.fov = 40;
    v.zoom = 0.44;
    v.playerObject.position.y = -5; // Platz für Teile über dem Kopf
    v.background = null;
    v.animation = new skinview3d.IdleAnimation();
    v.playerObject.rotation.y = -0.5;
    return v;
  }

  function material(p) {
    const opts = { color: p.color, roughness: 0.62, metalness: 0.04 };
    if (p.glow) { opts.emissive = p.color; opts.emissiveIntensity = p.opacity !== undefined && p.opacity < 1 ? 0.4 : 0.7; }
    if (p.opacity !== undefined && p.opacity < 1) { opts.transparent = true; opts.opacity = p.opacity; opts.depthWrite = false; }
    return new C.Mat(opts);
  }

  function box(p) {
    const [x, y, z] = p.from, [w, h, d] = p.size;
    const m = new C.Mesh(new C.Box(w, h, d), material(p));
    m.position.set(x + w / 2, y + h / 2, z + d / 2);
    if (p.rot) m.rotation.set(p.rot[0] * DEG, p.rot[1] * DEG, p.rot[2] * DEG);
    meshes.push(m);
    return m;
  }

  function clear() {
    for (const m of meshes) { m.parent && m.parent.remove(m); m.geometry.dispose(); m.material.dispose(); }
    for (const pt of particles) { pt.mesh.parent && pt.mesh.parent.remove(pt.mesh); pt.mesh.geometry.dispose(); pt.mesh.material.dispose(); }
    meshes = []; groups = []; particles = []; auras = [];
  }

  // Woran eine Gruppe hängt: Kopf, Körper, Arme oder Beine (Koordinaten siehe tools/cosmetics_v2.py)
  const HEAD_SLOTS = ['hat', 'bandana', 'face', 'head'];
  function boneOf(skin, def, g) {
    const name = g.bone || (HEAD_SLOTS.includes(def.slot) ? 'head' : 'body');
    const arm = skin.slim ? 0.5 : 1;
    switch (name) {
      case 'head': return { parent: skin.head, off: [0, 0, 0] };
      case 'armL': return { parent: skin.leftArm, off: [arm, 2, 0] };
      case 'armR': return { parent: skin.rightArm, off: [-arm, 2, 0] };
      case 'legL': return { parent: skin.leftLeg, off: [0, 0, 0.1] };
      case 'legR': return { parent: skin.rightLeg, off: [0, 0, 0.1] };
      default: return { parent: skin.body, off: [0, 6, 0] }; // Körpergruppe sitzt in der Körpermitte, nicht am Hals
    }
  }

  // Baut die Cosmetics in einen Viewer ein (für Hauptansicht und Vorschaubilder)
  function build(v, ids, defs) {
    const skin = v.playerObject.skin;
    for (const id of ids) {
      const def = defs.find((d) => d.id === id);
      if (!def) continue;
      if (def.slot === 'aura') { auras.push(def.particle); continue; }
      const nodes = [];
      for (const g of def.groups || []) {
        const node = new C.Mesh(); // leerer Knoten als Drehpunkt
        const nested = g.parent !== undefined && nodes[g.parent];
        const { parent, off } = boneOf(skin, def, g);
        const o = nested ? [0, 0, 0] : off;
        const base = g.pivot[1] + o[1];
        node.position.set(g.pivot[0] + o[0], base, g.pivot[2] + o[2]);
        nodes.push(node);
        const glows = [];
        for (const p of g.parts) {
          const m = box(p);
          if (p.glow) glows.push(m.material);
          node.add(m);
        }
        (nested ? nodes[g.parent] : parent).add(node); // Gelenk: Handflügel hängt am Oberflügel
        meshes.push(node);
        groups.push({ node, spec: g, base, glows, glowBase: glows.map((mt) => mt.emissiveIntensity) });
      }
    }
    poseGroups(0);
  }

  function poseGroups(t) {
    for (const g of groups) {
      const { node, spec, base } = g;
      const rot = [...(spec.rot || [0, 0, 0])];
      for (const o of spec.osc || []) rot['xyz'.indexOf(o.axis)] += Math.sin(t * o.speed * 2 + (o.phase || 0)) * o.amp;
      if (spec.spin) rot[1] += t * spec.spin;
      node.rotation.set(rot[0] * DEG, rot[1] * DEG, rot[2] * DEG);
      node.position.y = base + (spec.bob ? Math.sin(t * spec.bob.speed * 2) * spec.bob.amp : 0);
      if (spec.pulse) {
        const k = 0.55 + 0.45 * Math.sin(t * spec.pulse * 2);
        g.glows.forEach((mt, i) => { mt.emissiveIntensity = g.glowBase[i] * k; });
      }
    }
  }

  // ---------- Partikel ----------
  const FX = {
    snow:    { rate: 14, color: ['#ffffff', '#dff4ff'], size: 0.7, life: 4.5, glow: false },
    flame:   { rate: 22, color: ['#ff5a14', '#ffb02e', '#ffd34d'], size: 0.8, life: 1.1, glow: true },
    spark:   { rate: 18, color: ['#ffd228', '#fff6b0'], size: 0.45, life: 0.45, glow: true },
    portal:  { rate: 20, color: ['#a05cff', '#c77dff', '#ff5fd2'], size: 0.55, life: 1.4, glow: true },
    cherry:  { rate: 8, color: ['#ffb3d1', '#ff8fbd', '#ffe3ee'], size: 0.8, life: 4.5, glow: false },
    sparkle: { rate: 12, color: ['#ffffff', '#ffd228'], size: 0.5, life: 1.8, glow: true },
    butterfly: { rate: 3.5, color: ['#bfefff', '#5cc8ff', '#ffffff'], size: 0.9, life: 5, glow: true, shape: 'butterfly' },
    heart:   { rate: 4, color: ['#ff4f86', '#ff7aa5'], size: 0.5, life: 2.6, glow: true, shape: 'heart' },
    note:    { rate: 4, color: ['#5cc8ff', '#ffd228', '#ff5fd2', '#3ad06b'], size: 0.5, life: 2.6, glow: true, shape: 'note' },
    star:    { rate: 9, color: ['#ffd228', '#ffffff', '#fff1a8'], size: 0.45, life: 2.2, glow: true, shape: 'star' },
  };
  // kleine Formen aus Würfeln (Größe = fx.size)
  function shapeMesh(fx, color) {
    const mat = material({ color, glow: fx.glow, opacity: 0.95 });
    const s = fx.size;
    const root = new C.Mesh();
    const add = (x, y, w, h, d = s) => { const m = new C.Mesh(new C.Box(w, h, d), mat); m.position.set(x, y, 0); root.add(m); return m; };
    if (fx.shape === 'heart') { add(-s * 0.55, s * 0.5, s, s); add(s * 0.55, s * 0.5, s, s); add(0, -s * 0.3, s * 1.4, s * 1.2); add(0, -s, s * 0.5, s * 0.6); }
    else if (fx.shape === 'note') { add(0, s * 1.2, s * 0.35, s * 3); add(-s * 0.45, 0, s * 1.2, s * 0.9); add(s * 0.5, s * 2.4, s * 0.9, s * 0.45); }
    else if (fx.shape === 'star') { add(0, 0, s * 2.4, s * 0.6); add(0, 0, s * 0.6, s * 2.4); add(0, 0, s, s); }
    else if (fx.shape === 'butterfly') { root.userData.wings = [add(-s * 0.55, 0, s, s * 1.4, s * 0.15), add(s * 0.55, 0, s, s * 1.4, s * 0.15)]; add(0, 0, s * 0.25, s * 1.3, s * 0.3); }
    return root;
  }
  const rnd = (a, b) => a + Math.random() * (b - a);

  function spawn(type) {
    const fx = FX[type];
    const color = fx.color[Math.floor(Math.random() * fx.color.length)];
    const mesh = fx.shape ? shapeMesh(fx, color) : new C.Mesh(new C.Box(fx.size, fx.size, fx.size), material({ color, glow: fx.glow, opacity: 0.95 }));
    const a = rnd(0, Math.PI * 2), r = rnd(5, 11);
    const p = { mesh, type, age: 0, life: fx.life * rnd(0.8, 1.2), vx: 0, vy: 0, vz: 0, a, r };
    if (type === 'snow' || type === 'cherry') { mesh.position.set(Math.cos(a) * r, rnd(12, 20), Math.sin(a) * r); p.vy = type === 'snow' ? -4.5 : -3; }
    if (type === 'flame') { mesh.position.set(rnd(-6, 6), rnd(-24, -14), rnd(-5, 5)); p.vy = rnd(5, 9); }
    if (type === 'spark') { mesh.position.set(rnd(-8, 8), rnd(-22, 8), rnd(-7, 7)); p.vx = rnd(-8, 8); p.vy = rnd(-8, 8); p.vz = rnd(-8, 8); }
    if (type === 'portal') { p.y0 = rnd(-24, 10); mesh.position.set(Math.cos(a) * 11, p.y0, Math.sin(a) * 11); }
    if (type === 'sparkle') { mesh.position.set(Math.cos(a) * 9, rnd(-24, -18), Math.sin(a) * 9); p.vy = rnd(6, 9); }
    if (type === 'heart' || type === 'note') { mesh.position.set(rnd(-7, 7), rnd(4, 10), rnd(-5, 5)); p.vy = rnd(2.5, 4); p.vx = rnd(-1, 1); }
    if (type === 'star') { mesh.position.set(Math.cos(a) * r, rnd(-20, 10), Math.sin(a) * r); p.spinZ = rnd(-3, 3); }
    if (type === 'butterfly') { p.y0 = rnd(-14, 8); p.r = rnd(8, 12); p.speed = rnd(0.5, 0.9) * (Math.random() < 0.5 ? -1 : 1); mesh.position.set(Math.cos(a) * p.r, p.y0, Math.sin(a) * p.r); }
    fxRoot.add(mesh);
    particles.push(p);
  }

  function stepParticles(dt) {
    if (!fxRoot) return;
    for (const type of auras) {
      const fx = FX[type];
      if (fx && Math.random() < fx.rate * dt) spawn(type);
    }
    particles = particles.filter((p) => {
      p.age += dt;
      const m = p.mesh, k = p.age / p.life;
      if (k >= 1) {
        fxRoot.remove(m);
        m.traverse((c) => { c.geometry && c.geometry.dispose(); c.material && c.material.dispose && c.material.dispose(); });
        return false;
      }
      if (p.type === 'snow' || p.type === 'cherry') {
        m.position.y += p.vy * dt;
        m.position.x += Math.sin(time * 2 + p.a) * dt * 1.5;
        m.rotation.x += dt * (p.type === 'cherry' ? 3 : 1); m.rotation.z += dt * 2;
      } else if (p.type === 'portal') {
        const rr = 11 * (1 - k);
        const ang = p.a + k * 4;
        m.position.set(Math.cos(ang) * rr, p.y0 + Math.sin(k * 3) * 2, Math.sin(ang) * rr);
      } else if (p.type === 'butterfly') {
        const ang = p.a + p.age * p.speed;
        m.position.set(Math.cos(ang) * p.r, p.y0 + Math.sin(p.age * 1.7) * 2.5, Math.sin(ang) * p.r);
        m.rotation.y = -ang + (p.speed > 0 ? 0 : Math.PI);
        for (const w of m.userData.wings || []) w.scale.x = 0.35 + Math.abs(Math.sin(p.age * 14)) * 0.65;
      } else {
        m.position.x += p.vx * dt; m.position.y += p.vy * dt; m.position.z += p.vz * dt;
        if (p.spinZ) m.rotation.z += p.spinZ * dt;
        if (p.type === 'heart' || p.type === 'note') m.position.x += Math.sin(time * 3 + p.a) * dt * 1.2;
      }
      const s = p.type === 'flame' ? 1 - k : (p.type === 'sparkle' || p.type === 'star') ? 0.6 + Math.sin(k * Math.PI * 4) * 0.4 : 1;
      m.scale.setScalar(Math.max(0.05, s));
      const fade = 0.95 * (k > 0.7 ? (1 - k) / 0.3 : k < 0.1 ? k / 0.1 : 1);
      m.traverse((c) => { if (c.material && c.material.transparent) c.material.opacity = fade; });
      return true;
    });
  }

  function loop(now) {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    time += dt;
    poseGroups(time);
    stepParticles(dt);
    requestAnimationFrame(loop);
  }

  // Cape und Elytra blattdünn statt 1–2 Pixel dick
  function applyThin() {
    const k = state.thinCape ? 0.12 : 1;
    const po = viewer.playerObject;
    if (po.cape) po.cape.scale.z = k;
    if (po.elytra) for (const w of [po.elytra.leftWing, po.elytra.rightWing]) {
      const m = w && w.children[0];
      if (m) { m.scale.z = k; m.position.z = state.thinCape ? -0.3 : -1; }
    }
  }

  // ---------- Capes (auch animiert: Einzelbilder untereinander) ----------
  let capeTimer = null;
  function capeImage(src) {
    return new Promise((res, rej) => { const img = new Image(); img.onload = () => res(img); img.onerror = rej; img.src = src; });
  }
  // HD-Capes glätten (sonst flimmern Kanten als gepunktete Linien)
  function smoothCape(width) {
    const tex = viewer.capeTexture;
    if (!tex) return;
    if (width >= 128) {
      tex.magFilter = 1006;          // THREE.LinearFilter
      tex.minFilter = 1008;          // THREE.LinearMipmapLinearFilter
      tex.generateMipmaps = true;
      tex.anisotropy = 8;
    }
    tex.needsUpdate = true;
  }

  async function setCape(src, elytra) {
    clearInterval(capeTimer);
    capeTimer = null;
    if (!src) { viewer.resetCape(); return; }
    const img = await capeImage(src);
    const fh = img.width / 2;
    const frames = img.height > fh && img.height % fh === 0 ? img.height / fh : 1;
    const opts = { backEquipment: elytra ? 'elytra' : 'cape' };
    if (frames === 1) {
      await viewer.loadCape(img, opts);
      smoothCape(img.width);
      applyThin();
      return;
    }
    // Animiert: erstes Bild laden, danach nur noch in die vorhandene Textur zeichnen
    const frame = document.createElement('canvas');
    frame.width = img.width; frame.height = fh;
    frame.getContext('2d').drawImage(img, 0, 0, img.width, fh, 0, 0, img.width, fh);
    await viewer.loadCape(frame, opts);
    smoothCape(img.width);
    applyThin();
    const target = viewer.capeCanvas;
    const ctx = target.getContext('2d');
    let i = 1;
    capeTimer = setInterval(() => {
      ctx.clearRect(0, 0, target.width, target.height);
      ctx.drawImage(img, 0, i * fh, img.width, fh, 0, 0, target.width, target.width / 2);
      viewer.capeTexture.needsUpdate = true;
      i = (i + 1) % frames;
    }, 100);
  }

  // ---------- Öffentliche Funktionen ----------

  function fit() {
    if (!viewer) return;
    const host = viewer.canvas.parentElement;
    if (host && host.clientWidth && host.clientHeight) viewer.setSize(host.clientWidth, host.clientHeight);
  }

  // Den einen Viewer in einen Platzhalter verschieben (spart WebGL-Kontexte)
  function mount(host) {
    if (!viewer) {
      viewer = create(host);
      C = grabCtors(viewer);
      fxRoot = new C.Mesh();
      viewer.playerObject.skin.add(fxRoot);
      new ResizeObserver(fit).observe(host);
      requestAnimationFrame(loop);
    } else if (viewer.canvas.parentElement !== host) {
      host.appendChild(viewer.canvas);
      new ResizeObserver(fit).observe(host);
    }
    requestAnimationFrame(fit);
  }

  async function update(next = {}) {
    Object.assign(state, next);
    if (!viewer) return;
    if ('skin' in next || 'slim' in next) {
      if (state.skin) await viewer.loadSkin(state.skin, { model: state.slim ? 'slim' : 'default' });
      else viewer.resetSkin();
    }
    if ('cape' in next || 'elytra' in next) await setCape(state.cape, state.elytra);
    applyThin();
    if ('cosmetics' in next || 'defs' in next || 'skin' in next || 'slim' in next) {
      clear();
      build(viewer, state.cosmetics, state.defs);
    }
  }

  function setAnimation(kind) {
    if (!viewer) return;
    viewer.animation = kind === 'walk' ? new skinview3d.WalkingAnimation()
      : kind === 'run' ? new skinview3d.RunningAnimation()
      : kind === 'fly' ? new skinview3d.FlyingAnimation()
      : kind === 'none' ? null : new skinview3d.IdleAnimation();
  }
  const setAutoRotate = (on) => { if (viewer) { viewer.autoRotate = on; viewer.autoRotateSpeed = 1.2; } };
  const turn = (angle) => { if (viewer) viewer.playerObject.rotation.y = angle; };
  const setZoom = (z) => { if (viewer) viewer.zoom = z; };

  // Vorschaubilder für Karten. list: ['id', …] oder [{ key, ids: [...] }, …] (z. B. ganze Sets)
  async function snapshots(defs, skin, slim, list, size = 220) {
    const host = document.createElement('div');
    host.style.cssText = `position:fixed;left:-9999px;top:0;width:${size}px;height:${Math.round(size * 1.15)}px`;
    document.body.appendChild(host);
    const v = create(host, { snapshots: true });
    v.animation = null;
    v.setSize(size, Math.round(size * 1.15));
    if (!C) C = grabCtors(v);
    if (skin) await v.loadSkin(skin, { model: slim ? 'slim' : 'default' });
    const out = {};
    const saved = { meshes, groups, particles, auras };
    for (const entry of list) {
      const key = typeof entry === 'string' ? entry : entry.key;
      const ids = typeof entry === 'string' ? [entry] : entry.ids;
      const slots = ids.map((id) => (defs.find((d) => d.id === id) || {}).slot).filter(Boolean);
      if (!slots.length) continue;
      meshes = []; groups = []; particles = []; auras = [];
      build(v, ids, defs);
      // Kamera je nach Slot: Kopfteile nah, Flügel von hinten, Schild von links, Schuhe unten …
      const has = (...xs) => slots.some((sl) => xs.includes(sl));
      const onlyHead = slots.every((sl) => HEAD_SLOTS.includes(sl) || sl === 'aura') && !slots.every((sl) => sl === 'aura');
      let view = { rot: -0.55, y: -3, zoom: 0.74, x: 0 };
      if (onlyHead) view = { rot: -0.55, y: -9, zoom: 1.0, x: 0 };
      if (slots.length === 1 && slots[0] === 'aura') view = { rot: -0.4, y: -3, zoom: 0.72, x: 0 };
      if (has('wings', 'back')) view = { rot: Math.PI * 0.86, y: -4, zoom: 0.6, x: 0 };
      if (has('shield')) view = { rot: -1.15, y: 0, zoom: 0.9, x: 0 };
      if (has('hand') && slots.length === 1) view = { rot: 1.05, y: 0, zoom: 0.85, x: 0 };
      if (has('shoes') && slots.length === 1) view = { rot: -0.5, y: 9, zoom: 1.25, x: 0 };
      if (has('buddy') && slots.length === 1) view = { rot: -0.3, y: 2, zoom: 0.78, x: -9 };
      v.playerObject.rotation.y = entry.rot ?? view.rot;
      v.playerObject.position.y = entry.y ?? view.y;
      v.playerObject.position.x = entry.x ?? view.x;
      v.zoom = entry.zoom ?? view.zoom;
      if (entry.t !== undefined) poseGroups(entry.t);
      // Auren: Partikel kurz vorlaufen lassen, damit man sie auf dem Bild sieht
      let tmpFx = null;
      if (auras.length) {
        tmpFx = new C.Mesh(); v.playerObject.skin.add(tmpFx);
        const keep = fxRoot; fxRoot = tmpFx;
        for (let i = 0; i < 80; i++) { time += 0.05; stepParticles(0.05); }
        fxRoot = keep;
      }
      v.render();
      out[key] = v.canvas.toDataURL('image/png');
      if (tmpFx) { tmpFx.parent.remove(tmpFx); tmpFx.traverse((c) => { c.geometry && c.geometry.dispose(); }); }
      v.playerObject.position.x = 0;
      for (const m of meshes) { m.parent && m.parent.remove(m); m.geometry && m.geometry.dispose(); m.material && m.material.dispose && m.material.dispose(); }
    }
    ({ meshes, groups, particles, auras } = saved);
    v.dispose();
    host.remove();
    return out;
  }

  // Kleiner Hüpfer, wenn man etwas anzieht
  function pop() {
    if (!viewer) return;
    const po = viewer.playerObject, t0 = performance.now();
    const step = (now) => {
      const k = Math.min(1, (now - t0) / 450);
      po.scale.setScalar(1 + Math.sin(k * Math.PI) * 0.06 * (1 - k * 0.3));
      if (k < 1) requestAnimationFrame(step); else po.scale.setScalar(1);
    };
    requestAnimationFrame(step);
  }

  return { mount, update, setAnimation, setAutoRotate, turn, setZoom, snapshots, pop, get state() { return state; } };
})();
