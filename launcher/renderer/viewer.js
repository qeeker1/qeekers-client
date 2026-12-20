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

  // Baut die Cosmetics in einen Viewer ein (für Hauptansicht und Vorschaubilder)
  function build(v, ids, defs) {
    const skin = v.playerObject.skin;
    for (const id of ids) {
      const def = defs.find((d) => d.id === id);
      if (!def) continue;
      if (def.slot === 'aura') { auras.push(def.particle); continue; }
      const parent = def.slot === 'head' ? skin.head : skin.body;
      const yOff = def.slot === 'head' ? 0 : 6; // Körpergruppe sitzt in der Körpermitte, nicht am Hals
      const nodes = [];
      for (const g of def.groups || []) {
        const node = new C.Mesh(); // leerer Knoten als Drehpunkt
        const nested = g.parent !== undefined && nodes[g.parent];
        const base = g.pivot[1] + (nested ? 0 : yOff);
        node.position.set(g.pivot[0], base, g.pivot[2]);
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
  };
  const rnd = (a, b) => a + Math.random() * (b - a);

  function spawn(type) {
    const fx = FX[type];
    const color = fx.color[Math.floor(Math.random() * fx.color.length)];
    const mesh = new C.Mesh(new C.Box(fx.size, fx.size, fx.size), material({ color, glow: fx.glow, opacity: 0.95 }));
    const a = rnd(0, Math.PI * 2), r = rnd(5, 11);
    const p = { mesh, type, age: 0, life: fx.life * rnd(0.8, 1.2), vx: 0, vy: 0, vz: 0, a, r };
    if (type === 'snow' || type === 'cherry') { mesh.position.set(Math.cos(a) * r, rnd(12, 20), Math.sin(a) * r); p.vy = type === 'snow' ? -4.5 : -3; }
    if (type === 'flame') { mesh.position.set(rnd(-6, 6), rnd(-24, -14), rnd(-5, 5)); p.vy = rnd(5, 9); }
    if (type === 'spark') { mesh.position.set(rnd(-8, 8), rnd(-22, 8), rnd(-7, 7)); p.vx = rnd(-8, 8); p.vy = rnd(-8, 8); p.vz = rnd(-8, 8); }
    if (type === 'portal') { p.y0 = rnd(-24, 10); mesh.position.set(Math.cos(a) * 11, p.y0, Math.sin(a) * 11); }
    if (type === 'sparkle') { mesh.position.set(Math.cos(a) * 9, rnd(-24, -18), Math.sin(a) * 9); p.vy = rnd(6, 9); }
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
      if (k >= 1) { fxRoot.remove(m); m.geometry.dispose(); m.material.dispose(); return false; }
      if (p.type === 'snow' || p.type === 'cherry') {
        m.position.y += p.vy * dt;
        m.position.x += Math.sin(time * 2 + p.a) * dt * 1.5;
        m.rotation.x += dt * (p.type === 'cherry' ? 3 : 1); m.rotation.z += dt * 2;
      } else if (p.type === 'portal') {
        const rr = 11 * (1 - k);
        const ang = p.a + k * 4;
        m.position.set(Math.cos(ang) * rr, p.y0 + Math.sin(k * 3) * 2, Math.sin(ang) * rr);
      } else {
        m.position.x += p.vx * dt; m.position.y += p.vy * dt; m.position.z += p.vz * dt;
      }
      const s = p.type === 'flame' ? 1 - k : p.type === 'sparkle' ? 0.6 + Math.sin(k * Math.PI * 4) * 0.4 : 1;
      m.scale.setScalar(Math.max(0.05, s));
      if (m.material.transparent) m.material.opacity = 0.95 * (k > 0.7 ? (1 - k) / 0.3 : 1);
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
      const onlyHead = slots.every((sl) => sl === 'head' || sl === 'aura');
      const back = slots.includes('back') || slots.includes('pet');
      v.playerObject.rotation.y = entry.rot ?? (back ? Math.PI * 0.82 : -0.55);
      v.playerObject.position.y = entry.y ?? (onlyHead ? -9 : -3);
      v.zoom = entry.zoom ?? (onlyHead ? (slots.includes('aura') && slots.length === 1 ? 0.72 : 1.0) : 0.74);
      if (entry.t !== undefined) poseGroups(entry.t);
      v.render();
      out[key] = v.canvas.toDataURL('image/png');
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
