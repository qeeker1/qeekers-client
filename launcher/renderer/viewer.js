// 3D-Spielervorschau auf Basis von skinview3d (vendor/skinview3d.bundle.js).
// Zeigt Skin, Cape oder Elytra und die Qeekers-Cosmetics inkl. Animationen und Partikeln.
window.QViewer = (function () {
  const DEG = Math.PI / 180;
  let viewer = null;
  let C = null; // three.js-Klassen aus dem vorhandenen Modell
  const state = { skin: null, slim: false, cape: null, elytra: false, cosmetics: [], defs: [], adjust: {}, thinCape: true };
  let groups = [];   // { node, spec }
  let meshes = [];   // alle Cosmetic-Meshes (zum Aufräumen)
  let particles = []; let auras = []; let fxRoot = null;
  let last = performance.now(); let time = 0;

  function grabCtors(v) {
    const headMesh = v.playerObject.skin.head.children[0];
    const Box = headMesh.geometry.constructor;
    const map = v.playerObject.skin.layer1Material.map;
    return {
      Mesh: headMesh.constructor, Box, Mat: v.playerObject.skin.layer1Material.constructor,
      Geo: Object.getPrototypeOf(Box.prototype).constructor, Attr: headMesh.geometry.attributes.position.constructor,
      Tex: map ? map.constructor : null, colorSpace: map ? map.colorSpace : undefined,
    };
  }

  function create(host, opts = {}) {
    const canvas = document.createElement('canvas');
    host.appendChild(canvas);
    const v = new skinview3d.SkinViewer({
      canvas, width: host.clientWidth || 300, height: host.clientHeight || 400,
      preserveDrawingBuffer: !!opts.snapshots,
      pixelRatio: opts.snapshots ? 1 : Math.min(window.devicePixelRatio || 1, 1.5),   // weniger Pixel = flüssiger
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


  // ---------- Textur-Modelle (Würfel/Flächen mit Pixel-Texturen, siehe tools/qtex.py) ----------
  const texCache = {};
  function grabTex(v) {
    const t = v && (v.skinTexture || v.capeTexture);
    if (t && !C.Tex) { C.Tex = t.constructor; C.colorSpace = t.colorSpace; }
  }
  function loadTex(url) {
    grabTex(viewer);
    const img = new Image();
    const tex = new C.Tex(img);
    tex.magFilter = 1003; tex.minFilter = 1003; tex.generateMipmaps = false; // NearestFilter
    if (C.colorSpace) tex.colorSpace = C.colorSpace;
    const ready = new Promise((res) => { img.onload = () => { tex.needsUpdate = true; res(); }; img.onerror = () => res(); });
    img.src = url;
    return { tex, ready };
  }
  function texFor(def) {
    if (!def.texImg) return null;
    if (!texCache[def.id]) {
      const c = loadTex(def.texImg);
      const e = def.texEmi ? loadTex(def.texEmi) : null;
      texCache[def.id] = { tex: c.tex, etex: e && e.tex, ready: Promise.all([c.ready, e ? e.ready : null]) };
    }
    return texCache[def.id];
  }
  function texReady(defs, ids) {
    return Promise.all(ids.map((id) => defs.find((d) => d.id === id)).filter(Boolean).map((d) => (texFor(d) || {}).ready));
  }
  // Ecken je Seite (von außen gesehen: oben links, oben rechts, unten rechts, unten links)
  const FACE = {
    f: [[0, 1, 1], [1, 1, 1], [1, 0, 1], [0, 0, 1], [0, 0, 1]],
    b: [[1, 1, 0], [0, 1, 0], [0, 0, 0], [1, 0, 0], [0, 0, -1]],
    l: [[1, 1, 1], [1, 1, 0], [1, 0, 0], [1, 0, 1], [1, 0, 0]],
    r: [[0, 1, 0], [0, 1, 1], [0, 0, 1], [0, 0, 0], [-1, 0, 0]],
    t: [[0, 1, 0], [1, 1, 0], [1, 1, 1], [0, 1, 1], [0, 1, 0]],
    d: [[0, 0, 1], [1, 0, 1], [1, 0, 0], [0, 0, 0], [0, -1, 0]],
  };
  function rotMat(r) {
    const [a, b, c] = r.map((x) => x * DEG);
    const ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b), cc = Math.cos(c), sc = Math.sin(c);
    // R = Rx * Ry * Rz (wie three.js 'XYZ' und die Mod)
    return [
      [cb * cc, -cb * sc, sb],
      [ca * sc + sa * sb * cc, ca * cc - sa * sb * sc, -sa * cb],
      [sa * sc - ca * sb * cc, sa * cc + ca * sb * sc, ca * cb],
    ];
  }
  const mul = (m, v) => [m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2], m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2], m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2]];
  function cubeGeo(cubes, W, H) {
    const pos = [], nor = [], uv = [], idx = [];
    for (const c of cubes) {
      const [x, y, z] = c.from, [w, h, d] = c.size;
      const ctr = [x + w / 2, y + h / 2, z + d / 2];
      const R = c.rot ? rotMat(c.rot) : null;
      for (const side in c.faces) {
        const f = FACE[side], [u, v, uw, vh] = c.faces[side];
        const u0 = u / W, u1 = (u + uw) / W, v0 = 1 - v / H, v1 = 1 - (v + vh) / H;
        const uvs = [[u0, v0], [u1, v0], [u1, v1], [u0, v1]];
        const base = pos.length / 3;
        let n = f[4];
        if (R) n = mul(R, n);
        for (let k = 0; k < 4; k++) {
          let p = [x + f[k][0] * w, y + f[k][1] * h, z + f[k][2] * d];
          if (R) { const q = mul(R, [p[0] - ctr[0], p[1] - ctr[1], p[2] - ctr[2]]); p = [q[0] + ctr[0], q[1] + ctr[1], q[2] + ctr[2]]; }
          pos.push(...p); nor.push(...n); uv.push(...uvs[k]);
        }
        idx.push(base, base + 3, base + 2, base, base + 2, base + 1);
      }
    }
    const g = new C.Geo();
    g.setAttribute('position', new C.Attr(new Float32Array(pos), 3));
    g.setAttribute('normal', new C.Attr(new Float32Array(nor), 3));
    g.setAttribute('uv', new C.Attr(new Float32Array(uv), 2));
    g.setIndex(idx);
    return g;
  }
  function texMaterial(t, translucent) {
    const opts = { map: t.tex, roughness: 1, metalness: 0, side: 2, alphaTest: translucent ? 0.02 : 0.5 };
    if (translucent) { opts.transparent = true; opts.depthWrite = false; }
    if (t.etex) { opts.emissive = 0xffffff; opts.emissiveMap = t.etex; opts.emissiveIntensity = 1; }
    return new C.Mat(opts);
  }
  function addCubes(node, def, g, glows) {
    const t = texFor(def);
    if (!t || !g.cubes || !g.cubes.length) return;
    const [W, H] = def.texSize;
    for (const translucent of [false, true]) {
      const list = g.cubes.filter((c) => !!c.alpha === translucent);
      if (!list.length) continue;
      const mat = texMaterial(t, translucent);
      const m = new C.Mesh(cubeGeo(list, W, H), mat);
      if (translucent) m.renderOrder = 2;
      meshes.push(m);
      node.add(m);
      if (t.etex) glows.push(mat);
    }
  }

  // ---------- Overlays: animierter Farbverlauf direkt auf dem Skin (wie in der Mod) ----------
  // Die Skin-Materialien werden gegen umgefärbte Kopien getauscht – keine extra Würfel, kein Glasblock-Look.
  let overlays = []; // { mesh, orig }
  let ovMats = [];   // { mat, uni }
  const lin = (h) => { const n = parseInt(h.slice(1), 16); return [16, 8, 0].map((s) => Math.pow(((n >> s) & 255) / 255, 2.2)); };
  function overlayMaterial(orig, uni) {
    const m = orig.clone();
    m.customProgramCacheKey = () => 'qoverlay';
    m.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, uni);
      sh.vertexShader = 'varying vec3 vQPos;\nuniform mat4 uQInv;\n' + sh.vertexShader.replace('#include <project_vertex>',
        '#include <project_vertex>\n  vQPos = (uQInv * modelMatrix * vec4(transformed, 1.0)).xyz;');
      sh.fragmentShader = `varying vec3 vQPos;
uniform vec3 uQCols[6]; uniform float uQN; uniform float uQTime; uniform float uQSpeed; uniform float uQStrength; uniform float uQShine;
vec3 qPal(float g) {
  float x = fract(g) * uQN; float i = floor(x); float f = smoothstep(0.0, 1.0, x - i);
  vec3 a = uQCols[0]; vec3 b = uQCols[0];
  for (int k = 0; k < 6; k++) { if (float(k) == i) a = uQCols[k]; if (float(k) == mod(i + 1.0, uQN)) b = uQCols[k]; }
  return mix(a, b, f);
}
` + sh.fragmentShader
        .replace('#include <map_fragment>', `#include <map_fragment>
  float qL = dot(diffuseColor.rgb, vec3(0.299, 0.587, 0.114));
  float qG = (8.0 - vQPos.y) / 32.0 * 0.8 + vQPos.x * 0.012 - uQTime * uQSpeed;
  vec3 qC = qPal(qG);
  float qS = uQShine * pow(max(0.0, 1.0 - abs(fract((8.0 - vQPos.y) / 32.0 * 1.3 + vQPos.x * 0.03 - uQTime * 0.32) - 0.5) * 7.0), 2.0);
  diffuseColor.rgb = mix(diffuseColor.rgb, qC * (0.38 + 0.95 * qL), uQStrength) + qS * 0.55;`)
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n  totalEmissiveRadiance += qC * 0.2 * uQStrength + qS * 0.3;');
    };
    return m;
  }
  function applyOverlay(v, def) {
    const ov = def.overlay, skin = v.playerObject.skin;
    const cols = new Float32Array(18), list = ov.colors.slice(0, 6);
    list.forEach((h, i) => cols.set(lin(h), i * 3));
    const Mat4 = v.playerObject.matrixWorld.constructor;
    const uni = {
      uQCols: { value: cols }, uQN: { value: list.length }, uQTime: { value: time }, uQSpeed: { value: ov.speed ?? 0.12 },
      uQStrength: { value: ov.strength ?? 0.86 }, uQShine: { value: ov.shine ? 1 : 0 }, uQInv: { value: new Mat4() },
    };
    const skinMats = [skin.layer1Material, skin.layer1MaterialBiased, skin.layer2Material, skin.layer2MaterialBiased];
    const made = new Map();
    skin.traverse((o) => {
      if (!o.isMesh || !skinMats.includes(o.material)) return;
      if (!made.has(o.material)) { const mat = overlayMaterial(o.material, uni); made.set(o.material, mat); ovMats.push({ mat, uni }); }
      overlays.push({ mesh: o, orig: o.material });
      o.material = made.get(o.material);
      o.onBeforeRender = () => { uni.uQInv.value.copy(skin.matrixWorld).invert(); };
    });
  }
  function clearOverlays() {
    for (const o of overlays) { o.mesh.material = o.orig; o.mesh.onBeforeRender = () => {}; }
    for (const m of ovMats) m.mat.dispose();
    overlays = []; ovMats = [];
  }

  function clear() {
    clearOverlays();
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
      default:
        // Boden, Aura und Begleiter kippen nicht mit dem Körper (wie in der Mod)
        if (!g.bone && ['effect', 'aura', 'buddy'].includes(def.slot)) return { parent: skin, off: [0, 0, 0] };
        return { parent: skin.body, off: [0, 6, 0] }; // Körpergruppe sitzt in der Körpermitte, nicht am Hals
    }
  }

  // Baut die Cosmetics in einen Viewer ein (für Hauptansicht und Vorschaubilder)
  function build(v, ids, defs, adjust = {}) {
    const skin = v.playerObject.skin;
    for (const id of ids) {
      const def = defs.find((d) => d.id === id);
      if (!def) continue;
      const dy = adjust[id] || 0; // vom Spieler eingestellte Höhe (Brillen, Hüte …)
      if (def.particle) { auras.push(def.particle); continue; }
      if (def.overlay) { applyOverlay(v, def); continue; }
      const nodes = [];
      const tempo = Math.max(0, ...(def.groups || []).flatMap((g) => (g.osc || []).map((o) => o.moveSpeed || 0))); // ein Tempo für alle Achsen, sonst laufen sie auseinander
      for (const g of def.groups || []) {
        const node = new C.Mesh(); // leerer Knoten als Drehpunkt
        const nested = g.parent !== undefined && nodes[g.parent];
        const { parent, off } = boneOf(skin, def, g);
        const o = nested ? [0, 0, 0] : off;
        const base = g.pivot[1] + o[1] + (nested ? 0 : dy);
        node.position.set(g.pivot[0] + o[0], base, g.pivot[2] + o[2]);
        nodes.push(node);
        const glows = [];
        addCubes(node, def, g, glows);
        for (const p of g.parts || []) {
          const m = box(p);
          if (p.glow) glows.push(m.material);
          node.add(m);
        }
        (nested ? nodes[g.parent] : parent).add(node); // Gelenk: Handflügel hängt am Oberflügel
        meshes.push(node);
        groups.push({ node, spec: g, tempo, base, glows, glowBase: glows.map((mt) => mt.emissiveIntensity) });
      }
    }
    poseGroups(0);
  }

  // Fallen (speed > 0): 0 -> -dist, Steigen (speed < 0): 0 -> +dist, jeweils in Schleife
  const fallOff = (f, t) => Math.sign(f.speed) * ((t * Math.abs(f.speed) + f.phase * f.dist) % f.dist);
  function poseGroups(t) {
    for (const g of groups) {
      const { node, spec, base } = g;
      const rot = [...(spec.rot || [0, 0, 0])];
      for (const o of spec.osc || []) {
        const amp = o.amp * (1 + (o.move || 0) * motion), sp = o.speed, tt = t + (o.shape === 'noise' ? o.moveSpeed || 0 : g.tempo) * runTime; // Laufzeit aufsummiert, sonst springt die Phase beim Tempowechsel
        rot['xyz'.indexOf(o.axis)] += wave(o.shape, tt * sp * 2 + (o.phase || 0)) * amp;
      }
      if (spec.moveRot) for (let k = 0; k < 3; k++) rot[k] += spec.moveRot[k] * motion;
      if (spec.spin) rot[1] += t * spec.spin;
      node.rotation.set(rot[0] * DEG, rot[1] * DEG, rot[2] * DEG);
      if (spec.scale) node.scale.setScalar(spec.scale);
      node.position.y = base + (spec.bob ? Math.sin(t * spec.bob.speed * 2) * spec.bob.amp : 0)
        - (spec.fall ? fallOff(spec.fall, t) : 0);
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


  // ---------- Bewegungsformen für Animationen (gleich in der Mod) ----------
  // sine: gleichmäßig · flap: Flügelschlag (schneller Abschlag, langsamer Aufschlag) · noise: unruhig/organisch
  function wave(shape, x) {
    if (shape === 'flap') {
      const p = ((x / (Math.PI * 2)) % 1 + 1) % 1;
      return p < 0.35 ? Math.cos(Math.PI * p / 0.35) : -Math.cos(Math.PI * (p - 0.35) / 0.65);
    }
    if (shape === 'noise') return (Math.sin(x) + 0.5 * Math.sin(2.3 * x + 1.7) + 0.25 * Math.sin(4.1 * x + 3.1)) / 1.75;
    return Math.sin(x);
  }
  // 0 = steht, 1 = läuft/rennt/fliegt – Schweife und Flügel reagieren darauf
  let motion = 0, motionTarget = 0, runTime = 0;

  // ---------- Emotes (Keyframes aus resources/emotes.json) ----------
  const EBONES = { head: 'head', body: 'body', armL: 'leftArm', armR: 'rightArm', legL: 'leftLeg', legR: 'rightLeg' };
  let emote = null; // { def, start, prevAnim, onEnd }
  // Eine Pose = 8 Zeilen: 6 Knochen, dann Versatz [y, x, z] und Drehung der ganzen Figur [lean, turn, tilt].
  // Gleiche Rechnung wie EmoteDefs.pose in der Mod.
  const rowsOf = (f) => f._r || (f._r = [...Object.keys(EBONES).map((b) => f[b] || [0, 0, 0]), [f.y || 0, f.x || 0, f.z || 0], [f.lean || 0, f.turn || 0, f.tilt || 0]]);
  function emotePose(def, t) {
    const fr = def.frames, n = fr.length;
    if (def.loop) t = t % def.duration;
    t = Math.min(t, def.duration);
    let i = 0;
    while (i < n - 2 && fr[i + 1].t <= t) i++;
    const j = Math.min(i + 1, n - 1), a = fr[i], b = fr[j], h = b.t - a.t;
    let k = h > 0 ? Math.max(0, Math.min(1, (t - a.t) / h)) : 0;
    const A = rowsOf(a), B = rowsOf(b), out = [];
    if (def.flow && h > 0) { // fließend: Hermite-Kurve durch alle Posen, die Bewegung hält nicht bei jeder Pose an
      const wrap = def.loop;
      const p = i > 0 ? fr[i - 1] : wrap ? fr[n - 2] : a, q = j < n - 1 ? fr[j + 1] : wrap ? fr[1] : b;
      const hp = i > 0 ? a.t - p.t : wrap ? def.duration - p.t : 0, hq = j < n - 1 ? q.t - b.t : wrap ? q.t - fr[0].t : 0;
      const P = rowsOf(p), Q = rowsOf(q), k2 = k * k, k3 = k2 * k;
      // Drehungen über die Schleife hinweg (0° -> 360°) sollen nicht zurückspringen
      const fixP = (r, c) => i > 0 || !wrap ? P[r][c] : P[r][c] - rowsOf(fr[n - 1])[r][c] + rowsOf(fr[0])[r][c];
      const fixQ = (r, c) => j < n - 1 || !wrap ? Q[r][c] : Q[r][c] - rowsOf(fr[0])[r][c] + rowsOf(fr[n - 1])[r][c];
      for (let r = 0; r < 8; r++) out.push([0, 1, 2].map((c) => {
        const ma = hp + h > 0 && hp > 0 ? (B[r][c] - fixP(r, c)) / (hp + h) * h : 0, mb = hq > 0 ? (fixQ(r, c) - A[r][c]) / (h + hq) * h : 0;
        return (2 * k3 - 3 * k2 + 1) * A[r][c] + (k3 - 2 * k2 + k) * ma + (3 * k2 - 2 * k3) * B[r][c] + (k3 - k2) * mb;
      }));
      return out;
    }
    k = def.step ? (k < 0.85 ? 0 : (k - 0.85) / 0.15) : 0.5 - 0.5 * Math.cos(Math.PI * k);
    for (let r = 0; r < 8; r++) out.push([0, 1, 2].map((c) => A[r][c] + (B[r][c] - A[r][c]) * k));
    return out;
  }
  const PIVOT = 14; // Mitte der Figur über den Füßen, darum drehen sich Salto und Co.
  const HANG = { armL: [5, -2, 0], armR: [-5, -2, 0], legL: [1.9, -12, -0.1], legR: [-1.9, -12, -0.1], body: [0, -6, 0] };
  /** Hängt Skin, Cape und Elytra in eine gemeinsame Gruppe, die sich als Ganzes bewegen lässt. */
  function rigOf(v) {
    const po = v.playerObject;
    if (po.userData.rig) return po.userData.rig;
    const G = po.skin.constructor.name && Object.getPrototypeOf(po.skin.constructor);
    const rig = new G(), back = new G();
    for (const o of [...po.children]) rig.add(o);
    for (const o of [po.cape, po.elytra]) if (o) { back.add(o); o.position.y -= 8; }
    back.position.y = 8; rig.add(back); po.add(rig);
    return (po.userData.rig = { rig, back });
  }
  function applyPose(v, pose) {
    const skin = v.playerObject.skin, { rig, back } = rigOf(v);
    Object.keys(EBONES).forEach((bn, i) => {
      const part = skin[EBONES[bn]];
      if (!part) return;
      part.rotation.order = 'ZYX'; // wie Minecraft
      const r = pose ? pose[i] : [0, 0, 0];
      part.rotation.set(r[0] * DEG, r[1] * DEG, r[2] * DEG);
    });
    // Arme und Beine hängen am Körper und gehen mit, wenn er sich neigt oder dreht
    const body = skin.body;
    for (const bn in HANG) { const part = skin[EBONES[bn]]; part.position.set(...HANG[bn]); if (pose) part.position.applyEuler(body.rotation); }
    back.rotation.order = 'ZYX'; back.rotation.copy(body.rotation);
    const o = pose ? pose[6] : [0, 0, 0], r = pose ? pose[7] : [0, 0, 0], c = PIVOT - 16; // Figur-Ursprung liegt 16 über den Füßen
    rig.rotation.order = 'YXZ';
    rig.rotation.set(r[0] * DEG, r[1] * DEG, r[2] * DEG);
    rig.position.set(0, -c, 0).applyEuler(rig.rotation);
    rig.position.x += o[1]; rig.position.y += c + o[0]; rig.position.z += o[2];
  }
  function playEmote(def, opts = {}) {
    if (!viewer || !def) return;
    if (emote) stopEmote(false);
    emote = { def, start: time, prevAnim: viewer.animation, forever: !!opts.forever, onEnd: opts.onEnd };
    viewer.animation = null;
  }
  function stopEmote(callEnd = true) {
    if (emote && api.onEmoteStop) api.onEmoteStop();
    if (!emote || !viewer) return;
    const e = emote; emote = null;
    applyPose(viewer, null);
    for (const bn in EBONES) { const p = viewer.playerObject.skin[EBONES[bn]]; if (p) p.rotation.order = 'XYZ'; }
    viewer.animation = e.prevAnim;
    if (callEnd && e.onEnd) e.onEnd();
  }
  function stepEmote() {
    if (!emote || !viewer) return;
    const t = time - emote.start;
    if (!emote.def.loop && !emote.forever && t > emote.def.duration) { stopEmote(); return; }
    const dur = emote.def.duration;
    applyPose(viewer, emotePose(emote.def, emote.forever && !emote.def.loop ? t % (dur + 0.6) : t));
    // Sounds genau zur Bewegung (gleiche Zeiten wie in der Mod)
    const pt = emote.def.loop ? t % dur : emote.forever ? t % (dur + 0.6) : t;
    const prev = emote.lastT ?? -0.001;
    emote.lastT = pt;
    if (api.onSound && emote.def.sounds) {
      for (const c of emote.def.sounds) {
        const hit = pt >= prev ? c.t > prev && c.t <= pt : c.t > prev || c.t <= pt; // pt < prev = neuer Durchgang
        if (hit) api.onSound(c.s);
      }
    }
  }

  function loop(now) {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    time += dt;
    motion += (motionTarget - motion) * Math.min(1, dt * 3);
    runTime += motion * dt;
    poseGroups(time);
    for (const m of ovMats) m.uni.uQTime.value = time;
    stepEmote();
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
      grabTex(viewer);
    }
    if ('cape' in next || 'elytra' in next) await setCape(state.cape, state.elytra);
    applyThin();
    if ('cosmetics' in next || 'defs' in next || 'skin' in next || 'slim' in next || 'adjust' in next) {
      clear();
      build(viewer, state.cosmetics, state.defs, state.adjust || {});
    }
  }

  function setAnimation(kind) {
    motionTarget = kind === 'walk' ? 0.6 : kind === 'run' || kind === 'fly' ? 1 : 0;
    if (!viewer) return;
    viewer.animation = kind === 'walk' ? new skinview3d.WalkingAnimation()
      : kind === 'run' ? new skinview3d.RunningAnimation()
      : kind === 'fly' ? new skinview3d.FlyingAnimation()
      : kind === 'none' ? null : new skinview3d.IdleAnimation();
  }
  const setAutoRotate = (on) => { if (viewer) { viewer.autoRotate = on; viewer.autoRotateSpeed = 1.2; } };
  const turn = (angle) => { if (viewer) viewer.playerObject.rotation.y = angle; };
  const setZoom = (z) => { if (viewer) viewer.zoom = z; };
  const setOffset = (y) => { if (viewer) viewer.playerObject.position.y = y; };
  const setControls = (o = {}) => { if (viewer && viewer.controls) { viewer.controls.enableZoom = o.zoom !== false; viewer.controls.enableRotate = o.rotate !== false; } };

  // Vorschaubilder für Karten. list: ['id', …] oder [{ key, ids: [...] }, …] (z. B. ganze Sets)
  // Ein einziger unsichtbarer Viewer für alle Vorschaubilder: neue WebGL-Kontexte je Aufruf würden sonst
  // irgendwann den Haupt-Viewer verdrängen (Browser-Limit ~16 Kontexte → weiße Fläche).
  let snapV = null, snapHost = null, snapQueue = Promise.resolve();
  // PNG-Kodierung im Hintergrund (toBlob) statt synchron (toDataURL) – blockiert die Seite nicht
  const grabImage = (canvas) => new Promise((res) => {
    if (!canvas.toBlob) return res(canvas.toDataURL('image/png'));
    canvas.toBlob((b) => res(b ? URL.createObjectURL(b) : canvas.toDataURL('image/png')), 'image/png');
  });
  function snapshots(...args) {
    const run = () => doSnapshots(...args);
    snapQueue = snapQueue.then(run, run);
    return snapQueue;
  }
  async function doSnapshots(defs, skin, slim, list, size = 220) {
    if (!snapV) {
      snapHost = document.createElement('div');
      snapHost.style.cssText = `position:fixed;left:-9999px;top:0;width:${size}px;height:${Math.round(size * 1.15)}px`;
      document.body.appendChild(snapHost);
      snapV = create(snapHost, { snapshots: true });
      snapV.renderPaused = true;   // nur auf Anfrage rendern, nicht 60x pro Sekunde im Hintergrund
    }
    const v = snapV;
    v.animation = null;
    v.setSize(size, Math.round(size * 1.15));
    if (!C) C = grabCtors(v);
    if (skin) await v.loadSkin(skin, { model: slim ? 'slim' : 'default' });
    grabTex(v);
    const out = {};
    const saved = { meshes, groups, particles, auras, overlays, ovMats };
    for (const entry of list) {
      const key = typeof entry === 'string' ? entry : entry.key;
      const ids = typeof entry === 'string' ? [entry] : entry.ids;
      const slots = ids.map((id) => (defs.find((d) => d.id === id) || {}).slot).filter(Boolean);
      if (entry.emote) {
        applyPose(v, emotePose(entry.emote, entry.emoteT ?? entry.emote.duration * (entry.emote.shot ?? 0.45)));
        v.playerObject.rotation.y = entry.rot ?? -0.45; v.playerObject.position.y = entry.y ?? -3; v.zoom = entry.zoom ?? 0.7;
        v.render();
        out[key] = await grabImage(v.canvas);
        applyPose(v, null);
        continue;
      }
      if (!slots.length) continue;
      meshes = []; groups = []; particles = []; auras = []; overlays = []; ovMats = [];
      await texReady(defs, ids);
      build(v, ids, defs);
      // Kamera je nach Slot: Kopfteile nah, Flügel von hinten, Schild von links, Schuhe unten …
      const has = (...xs) => slots.some((sl) => xs.includes(sl));
      const onlyHead = slots.every((sl) => HEAD_SLOTS.includes(sl) || sl === 'aura') && !slots.every((sl) => sl === 'aura');
      let view = { rot: -0.55, y: -3, zoom: 0.74, x: 0 };
      if (onlyHead) view = { rot: -0.55, y: -13, zoom: 1.12, x: 0 };
      if (has('head')) view = { rot: -0.5, y: -12, zoom: 1.0, x: 0 }; // Kopf-Tier sitzt oben drauf – etwas weiter weg
      if (slots.length === 1 && ids.some((i) => /(cloud|planet|saturn)-hat$|halo$|-shard-crown$|^shard-crown$/.test(i))) view = { rot: -0.5, y: -14, zoom: 1.0, x: 0 }; // schwebt hoch über dem Kopf
      if (slots.length === 1 && slots[0] === 'aura') view = { rot: -0.4, y: -1, zoom: 0.6, x: 0 };
      if (has('pet') && slots.length === 1) view = { rot: -0.75, y: -7, zoom: 0.95, x: 0 };
      if (has('wings')) view = { rot: Math.PI * 0.9, y: -2, zoom: 0.5, x: 0 };
      else if (has('back')) view = { rot: Math.PI * 0.8, y: -3, zoom: 0.62, x: 0 };
      if (has('shield')) view = { rot: -1.15, y: 0, zoom: 0.9, x: 0 };
      if (has('hand') && slots.length === 1) view = { rot: 1.05, y: 0, zoom: 0.85, x: 0 };
      if (has('shoes') && slots.length === 1) view = { rot: -0.6, y: 14, zoom: 1.9, x: 0, only: ['leftLeg', 'rightLeg'] };
      if (has('buddy') && slots.length === 1) view = { rot: -0.6, y: ids.some((i) => /ghost|bee|drone|dragon/.test(i)) ? 8 : 13, zoom: 1.0, x: -16.4, only: [] };   // Begleiter groß zeigen, ohne Spieler
      v.playerObject.rotation.y = entry.rot ?? view.rot;
      v.playerObject.position.y = entry.y ?? view.y;
      v.playerObject.position.x = entry.x ?? view.x;
      v.zoom = entry.zoom ?? view.zoom;
      const PARTS = ['head', 'body', 'leftArm', 'rightArm', 'leftLeg', 'rightLeg'], sk = v.playerObject.skin;
      if (view.only) for (const k of PARTS) sk[k].visible = view.only.includes(k);
      // Flügel auf dem Bild offen zeigen: Zeitpunkt am Ende des Abschlags
      let snapT = entry.t;
      if (snapT === undefined && has('wings')) {
        const wd = ids.map((id) => defs.find((d) => d.id === id)).find((d) => d && d.slot === 'wings');
        const o = wd && (wd.groups || []).flatMap((g) => g.osc || []).find((x) => x.shape === 'flap');
        if (o) snapT = (0.35 * Math.PI * 2 - (o.phase || 0)) / (2 * o.speed);
      }
      if (snapT !== undefined) poseGroups(snapT);
      // Auren: Partikel kurz vorlaufen lassen, damit man sie auf dem Bild sieht
      let tmpFx = null;
      if (auras.length) {
        tmpFx = new C.Mesh(); v.playerObject.skin.add(tmpFx);
        const keep = fxRoot; fxRoot = tmpFx;
        for (let i = 0; i < 80; i++) { time += 0.05; stepParticles(0.05); }
        fxRoot = keep;
      }
      v.render();
      out[key] = await grabImage(v.canvas);
      if (tmpFx) { tmpFx.parent.remove(tmpFx); tmpFx.traverse((c) => { c.geometry && c.geometry.dispose(); }); }
      v.playerObject.position.x = 0;
      for (const k of PARTS) sk[k].visible = true;
      for (const m of meshes) { m.parent && m.parent.remove(m); m.geometry && m.geometry.dispose(); m.material && m.material.dispose && m.material.dispose(); }
      clearOverlays();
    }
    ({ meshes, groups, particles, auras, overlays, ovMats } = saved);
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

  const api = { mount, update, setAnimation, setAutoRotate, turn, setZoom, setOffset, setControls, snapshots, playEmote, stopEmote, emotePose, pop, onSound: null, onEmoteStop: null, get state() { return state; } };
  return api;
})();
