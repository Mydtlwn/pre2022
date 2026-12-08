// SARS-CoV-2 genome map in real 3D with three.js.
// The genome is a genuine cuboid with length, width AND height:
//   length = screen width (x), height = 45 px (y), width/depth = 45 px (z).
// Because width == height, the LEFT and RIGHT end faces are SQUARE.
// Everything visible is a three.js Mesh with lighting: the bar, the gene
// slices, the callout line, the inner/outer points and the text plates.
// No SVG, no DOM overlay: labels are CanvasTextures on thick 3D boxes.
// Reference NC_045512.2, 29,903 nt, 1-based inclusive CDS coordinates.
// All comments are in English.

import * as THREE from 'three';

// ---- Genome constants -------------------------------------------------
const GENOME_LENGTH = 29903;   // NC_045512.2 nucleotides
const CODON = 3;               // 3 nt encode 1 amino acid
const BAR_HEIGHT = 45;         // px, y axis (the "height")
const BAR_DEPTH = 45;          // px, z axis (the "width"); equal -> square ends
const TOP_RESERVE = 100;       // px margin above the bar, for ratio plates
const BOTTOM_RESERVE = 124;    // px margin below the bar, for gene plates

// A small tilt reveals the top face and one square end face, i.e. real 3D.
// The cuboid length is compensated so its projected x-span still equals W.
const TILT_X = -0.18;
const TILT_Y = -0.16;
const LENGTH_SCALE = 1 / Math.cos(TILT_Y);

// [name, start, end, color] - 1-based, inclusive, from NC_045512.2.
// Real overlaps kept: ORF1a/ORF1b (frameshift), ORF7a/ORF7b.
const SEGMENTS = [
  ["5'UTR",   1,     265,   0x3a4252],
  ["ORF1a",   266,   13483, 0x4f8ef7],
  ["ORF1b",   13468, 21555, 0x2f6fd0],
  ["S",       21563, 25384, 0xe0554e],
  ["ORF3a",   25393, 26220, 0xe8943a],
  ["E",       26245, 26472, 0xf2c14e],
  ["M",       26523, 27191, 0x8bc34a],
  ["ORF6",    27202, 27387, 0x4caf50],
  ["ORF7a",   27394, 27759, 0x26a69a],
  ["ORF7b",   27756, 27887, 0x00897b],
  ["ORF8",    27894, 28259, 0x26c6da],
  ["N",       28274, 29533, 0xab47bc],
  ["ORF10",   29558, 29674, 0x8e24aa],
  ["3'UTR",   29675, 29903, 0x3a4252],
];

// ---- Fold ratios ------------------------------------------------------
// Linear mapping of the whole genome onto the projected screen width W:
//   1 nt -> W/29903 px ; 1 aa -> 3W/29903 px.
// aaCeiling is a LINEAR fold, not a real protein count (UTRs / frameshift
// / stop codons are not subtracted).
function fold(W) {
  const ntPx = W / GENOME_LENGTH;
  return {
    W,
    ntPx,
    aaPx: CODON * ntPx,
    ntRatio: 1 / GENOME_LENGTH,
    aaRatio: CODON / GENOME_LENGTH,
    ntPercent: 100 / GENOME_LENGTH,
    aaPercent: 100 * CODON / GENOME_LENGTH,
    aaCeiling: GENOME_LENGTH / CODON,
    length3D: W * LENGTH_SCALE,
  };
}

// ---- Scene / camera / lights -----------------------------------------
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0b0e14);

let W = window.innerWidth;
let H = window.innerHeight;

// Orthographic pixel space: 1 world unit == 1 CSS px.
const camera = new THREE.OrthographicCamera(0, W, H, 0, 0.1, 3000);
camera.position.set(0, 0, 1000);

const canvas = document.getElementById('scene');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(W, H);

// Lighting is back: MeshStandardMaterial needs it to read as solid 3D.
const keyLight = new THREE.DirectionalLight(0xffffff, 2.1);
keyLight.position.set(-0.4 * W, 0.6 * H, 800);
scene.add(keyLight);
const fillLight = new THREE.DirectionalLight(0x88aaff, 0.7);
fillLight.position.set(0.7 * W, -0.3 * H, 500);
scene.add(fillLight);
scene.add(new THREE.AmbientLight(0xffffff, 0.55));

// The cuboid and everything attached to its edges live in this tilted group.
const genomeGroup = new THREE.Group();
genomeGroup.rotation.set(TILT_X, TILT_Y, 0);
scene.add(genomeGroup);

function disposeGroupChildren(group) {
  for (const child of [...group.children]) {
    group.remove(child);
    child.traverse((o) => {
      if (o.geometry) o.geometry.dispose();
      if (o.material) {
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of mats) {
          if (m.map) m.map.dispose();
          m.dispose();
        }
      }
    });
  }
}

// ---- The genuine 3D cuboid + gene slices ------------------------------
let barRoot = new THREE.Group();
genomeGroup.add(barRoot);

function buildBar(f) {
  disposeGroupChildren(barRoot);
  const L = f.length3D;

  // Length x height x width. Left/right faces are BAR_HEIGHT x BAR_DEPTH,
  // i.e. 45 x 45 SQUARE.
  const base = new THREE.Mesh(
    new THREE.BoxGeometry(L, BAR_HEIGHT, BAR_DEPTH),
    new THREE.MeshStandardMaterial({ color: 0x1b2230, roughness: 0.65 })
  );
  barRoot.add(base);

  // Each gene is its own thick box, slightly proud of the bar on all faces
  // so the segments read as separate solid blocks, not flat paint.
  for (const [name, start, end, color] of SEGMENTS) {
    const segNt = end - start + 1;
    const segLen = segNt * f.length3D / GENOME_LENGTH;
    const x = -L / 2 + (start - 1) * f.length3D / GENOME_LENGTH + segLen / 2;
    const seg = new THREE.Mesh(
      new THREE.BoxGeometry(segLen, BAR_HEIGHT - 3, BAR_DEPTH + 3),
      new THREE.MeshStandardMaterial({ color, roughness: 0.45, metalness: 0.05 })
    );
    seg.position.set(x, 0, 0);
    seg.userData = { name, start, end, segNt, segAa: segNt / CODON };
    barRoot.add(seg);

    // Edge highlight: a real 3D outline, not an SVG stroke.
    const edges = new THREE.LineSegments(
      new THREE.EdgesGeometry(seg.geometry),
      new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.18 })
    );
    edges.position.copy(seg.position);
    barRoot.add(edges);
  }
  return L;
}

// ---- 3D annotation plates (top / bottom margins) ---------------------
// CanvasTexture is painted onto the FRONT face of a thick Box. The other
// five faces use a solid material, so the plate itself has visible depth.
function roundRectPath(ctx, x, y, w, h, r) {
  const k = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + k, y);
  ctx.lineTo(x + w - k, y); ctx.quadraticCurveTo(x + w, y, x + w, y + k);
  ctx.lineTo(x + w, y + h - k); ctx.quadraticCurveTo(x + w, y + h, x + w - k, y + h);
  ctx.lineTo(x + k, y + h); ctx.quadraticCurveTo(x, y + h, x, y + h - k);
  ctx.lineTo(x, y + k); ctx.quadraticCurveTo(x, y, x + k, y);
  ctx.closePath();
}

function makePlate(w, h, draw) {
  const s = Math.min(window.devicePixelRatio || 1, 2);
  const cv = document.createElement('canvas');
  cv.width = Math.max(1, Math.ceil(w * s));
  cv.height = Math.max(1, Math.ceil(h * s));
  const ctx = cv.getContext('2d');
  ctx.scale(s, s);
  draw(ctx, w, h);
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = Math.min(4, renderer.capabilities.getMaxAnisotropy());

  const depth = 8;
  const front = new THREE.MeshBasicMaterial({ map: tex, transparent: true });
  const side = new THREE.MeshStandardMaterial({ color: 0x263247, roughness: 0.6 });
  // BoxGeometry material order: +x, -x, +y, -y, +z(front), -z
  const mesh = new THREE.Mesh(
    new THREE.BoxGeometry(w, h, depth),
    [side, side, side, side, front, side]
  );
  mesh.userData.texture = tex;
  return mesh;
}

let topPlate = null;
let bottomPlate = null;

function buildMarginPlates(f) {
  if (topPlate) { topPlate.geometry.dispose(); topPlate.material.forEach(m => { if (m.map) m.map.dispose(); m.dispose(); }); scene.remove(topPlate); }
  if (bottomPlate) { bottomPlate.geometry.dispose(); bottomPlate.material.forEach(m => { if (m.map) m.map.dispose(); m.dispose(); }); scene.remove(bottomPlate); }

  const pw = W - 28;
  const ph = TOP_RESERVE - 12;
  topPlate = makePlate(pw, ph, (ctx, w, h) => {
    roundRectPath(ctx, 0, 0, w, h, 8);
    ctx.fillStyle = 'rgba(18, 24, 36, 0.94)'; ctx.fill();
    ctx.strokeStyle = 'rgba(159, 179, 200, 0.35)'; ctx.lineWidth = 1; ctx.stroke();
    ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    ctx.fillStyle = '#f2f7ff';
    ctx.font = '700 15px ui-monospace, Menlo, Consolas, monospace';
    ctx.fillText('SARS-CoV-2 genome map  |  NC_045512.2  |  ' + GENOME_LENGTH.toLocaleString() + ' nt', 12, 9);
    ctx.font = '12px ui-monospace, Menlo, Consolas, monospace';
    ctx.fillStyle = '#c8d6e8';
    const l1 = '1 nt = ' + f.ntPx.toFixed(4) + ' px = ' + f.ntPercent.toFixed(6) + '% W   |   1 aa = 3 nt = ' + f.aaPx.toFixed(4) + ' px = ' + f.aaPercent.toFixed(6) + '% W';
    const l2 = 'nt ratio = 1/' + GENOME_LENGTH + ' = ' + f.ntRatio.toExponential(4) + '   |   aa ratio = 3/' + GENOME_LENGTH + ' = ' + f.aaRatio.toExponential(4) + '   |   aa ceiling = ' + f.aaCeiling.toFixed(2) + ' (linear)';
    const l3 = 'W = ' + f.W + ' px   |   cuboid = ' + Math.round(f.length3D) + ' x ' + BAR_HEIGHT + ' x ' + BAR_DEPTH + ' px (square end faces)   |   top / bottom margins reserved';
    ctx.fillText(l1, 12, 30); ctx.fillText(l2, 12, 48); ctx.fillText(l3, 12, 66);
  });
  topPlate.position.set(W / 2, TOP_RESERVE / 2, 0);
  topPlate.rotation.set(-0.05, 0.06, 0);
  scene.add(topPlate);

  const bw = W - 8;
  const bh = BOTTOM_RESERVE - 12;
  bottomPlate = makePlate(bw, bh, (ctx, w, h) => {
    roundRectPath(ctx, 0, 0, w, h, 8);
    ctx.fillStyle = 'rgba(18, 24, 36, 0.94)'; ctx.fill();
    ctx.strokeStyle = 'rgba(159, 179, 200, 0.35)'; ctx.lineWidth = 1; ctx.stroke();
    const ticks = [0, 5000, 10000, 15000, 20000, 25000, GENOME_LENGTH];
    ctx.font = '10px ui-monospace, Menlo, Consolas, monospace';
    for (const t of ticks) {
      const x = 4 + (t / GENOME_LENGTH) * (w - 8);
      ctx.fillStyle = 'rgba(200, 214, 232, 0.72)';
      ctx.textAlign = t === 0 ? 'left' : (t === GENOME_LENGTH ? 'right' : 'center');
      ctx.textBaseline = 'top';
      ctx.fillText(t.toLocaleString(), x, 6);
      ctx.strokeStyle = 'rgba(120, 140, 165, 0.65)';
      ctx.beginPath(); ctx.moveTo(x, 20); ctx.lineTo(x, 28); ctx.stroke();
    }
    SEGMENTS.forEach(([name, start, end], i) => {
      const mid = (start + end) / 2;
      const x = 4 + (mid / GENOME_LENGTH) * (w - 8);
      const y = i % 2 === 0 ? 42 : 62;
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillStyle = 'rgba(242, 247, 255, 0.92)';
      ctx.fillText(name + ' ' + Math.round((end - start + 1) / CODON) + 'aa', x, y);
    });
    ctx.textAlign = 'left'; ctx.textBaseline = 'bottom';
    ctx.fillStyle = 'rgba(200, 214, 232, 0.6)';
    ctx.fillText('Overlaps kept: ORF1a/ORF1b (frameshift), ORF7a/ORF7b  |  1-based inclusive', 10, h - 6);
  });
  bottomPlate.position.set(W / 2, H - BOTTOM_RESERVE / 2, 0);
  bottomPlate.rotation.set(-0.05, 0.06, 0);
  scene.add(bottomPlate);
}

// ---- Configurable 3D callout (new-able constructor) -------------------
// Four LONGITUDINAL edges of the cuboid (the ones running along x):
//   'top-front'    y = +h/2, z = +d/2
//   'top-back'     y = +h/2, z = -d/2
//   'bottom-front' y = -h/2, z = +d/2
//   'bottom-back'  y = -h/2, z = -d/2
// Short aliases 'top' / 'bottom' map to the front pair.
// The inner point sits ON one of those edges; the outer point sits OUTSIDE
// the cuboid (up or down) to fix the label direction.

const calloutRegistry = [];

const CALLOUT_DEFAULTS = {
  id: 'callout',
  visible: true,
  inner: {
    edge: 'top-front',
    t: 0.5,
    radius: 6,
    shape: 'sphere',        // 'sphere' | 'box' | 'diamond'
    fill: '#e0554e',
    fillOpacity: 1,
    outline: { color: '#ffffff', width: 2, opacity: 1 },
  },
  outer: {
    direction: 'up',        // 'up' | 'down' (outside the cuboid)
    offset: 92,
    radius: 6,
    shape: 'sphere',
    fill: '#26c6da',
    fillOpacity: 1,
    outline: { color: '#ffffff', width: 2, opacity: 1 },
  },
  line: {
    color: '#9fb3c8',
    width: 3,               // cylinder radius in px
    dash: [10, 6],          // solid / gap in px; [] -> one solid cylinder
    opacity: 0.95,
    radialSegments: 10,
  },
  label: {
    text: 'annotation',
    fontFamily: 'ui-monospace, Menlo, Consolas, monospace',
    fontSize: 30,           // INITIALISED to 30 px
    fontWeight: 700,
    color: '#f2f7ff',
    letterSpacing: '0.5px',
    gap: 14,
    background: 'rgba(11, 14, 20, 0.86)',
    padding: 8,
    borderRadius: 8,
    border: { color: 'rgba(159, 179, 200, 0.55)', width: 1.5 },
    opacity: 1,
    plate: { depth: 10, sideColor: '#263247' },
  },
};

function mergeDefaults(base, extra) {
  const out = Array.isArray(base) ? base.slice() : { ...base };
  for (const [k, v] of Object.entries(extra || {})) {
    const both = v && typeof v === 'object' && !Array.isArray(v)
      && out[k] && typeof out[k] === 'object' && !Array.isArray(out[k]);
    out[k] = both ? mergeDefaults(out[k], v) : v;
  }
  return out;
}

function pointGeometry(cfg) {
  const r = cfg.radius;
  if (cfg.shape === 'box') return new THREE.BoxGeometry(2 * r, 2 * r, 2 * r);
  if (cfg.shape === 'diamond') return new THREE.OctahedronGeometry(r * 1.25);
  return new THREE.SphereGeometry(r, 18, 14);
}

// A solid point plus a real 3D outline (slightly enlarged BackSide shell).
function makePoint(cfg) {
  const g = new THREE.Group();
  const geo = pointGeometry(cfg);
  const body = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({
    color: new THREE.Color(cfg.fill),
    transparent: cfg.fillOpacity < 1,
    opacity: cfg.fillOpacity,
    roughness: 0.35,
    metalness: 0.1,
  }));
  g.add(body);
  const ow = Math.max(0, cfg.outline.width);
  if (ow > 0) {
    const shell = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({
      color: new THREE.Color(cfg.outline.color),
      side: THREE.BackSide,
      transparent: cfg.outline.opacity < 1,
      opacity: cfg.outline.opacity,
    }));
    shell.scale.setScalar(1 + ow / Math.max(2, cfg.radius) * 0.55);
    g.add(shell);
  }
  return g;
}

function cylinderBetween(a, b, radius, material, radialSegments) {
  const dir = new THREE.Vector3().subVectors(b, a);
  const len = dir.length();
  if (len < 1e-6) return null;
  const mesh = new THREE.Mesh(
    new THREE.CylinderGeometry(radius, radius, len, radialSegments),
    material
  );
  mesh.position.copy(a).addScaledVector(dir, 0.5);
  mesh.quaternion.setFromUnitVectors(
    new THREE.Vector3(0, 1, 0), dir.normalize()
  );
  return mesh;
}

// Dash is built from several short cylinders, so even a dashed line is 3D.
function makeLine(a, b, cfg) {
  const g = new THREE.Group();
  const mat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(cfg.color),
    transparent: cfg.opacity < 1,
    opacity: cfg.opacity,
    roughness: 0.4,
  });
  const dir = new THREE.Vector3().subVectors(b, a);
  const total = dir.length();
  const unit = dir.clone().normalize();
  const dash = cfg.dash || [];
  if (!dash.length || dash.length < 2) {
    const m = cylinderBetween(a, b, cfg.width, mat, cfg.radialSegments);
    if (m) g.add(m);
    return g;
  }
  const solid = dash[0], gap = dash[1];
  for (let d = 0; d < total; d += solid + gap) {
    const s = Math.min(solid, total - d);
    if (s <= 0.5) break;
    const p0 = a.clone().addScaledVector(unit, d);
    const p1 = a.clone().addScaledVector(unit, d + s);
    const m = cylinderBetween(p0, p1, cfg.width, mat, cfg.radialSegments);
    if (m) g.add(m);
  }
  return g;
}

function makeLabelPlate(cfg) {
  const lb = cfg.label;
  const s = Math.min(window.devicePixelRatio || 1, 2);
  const font = lb.fontWeight + ' ' + lb.fontSize + 'px ' + lb.fontFamily;
  const probe = document.createElement('canvas').getContext('2d');
  probe.font = font;
  const spacingPx = parseFloat(lb.letterSpacing) || 0;
  const tw = probe.measureText(lb.text).width + Math.max(0, lb.text.length - 1) * spacingPx;
  const th = lb.fontSize * 1.35;
  const p = lb.padding, bw = lb.border.width;
  const w = tw + 2 * p + 2 * bw;
  const h = th + 2 * p + 2 * bw;

  const cv = document.createElement('canvas');
  cv.width = Math.max(1, Math.ceil(w * s));
  cv.height = Math.max(1, Math.ceil(h * s));
  const ctx = cv.getContext('2d');
  ctx.scale(s, s);
  roundRectPath(ctx, bw / 2, bw / 2, w - bw, h - bw, lb.borderRadius);
  ctx.fillStyle = lb.background; ctx.fill();
  if (bw > 0) { ctx.lineWidth = bw; ctx.strokeStyle = lb.border.color; ctx.stroke(); }
  ctx.font = font;
  if ('letterSpacing' in ctx) ctx.letterSpacing = lb.letterSpacing;
  ctx.fillStyle = lb.color;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(lb.text, w / 2, h / 2 + 1);

  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  const front = new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: lb.opacity });
  const side = new THREE.MeshStandardMaterial({
    color: new THREE.Color(lb.plate.sideColor), roughness: 0.55,
  });
  const mesh = new THREE.Mesh(
    new THREE.BoxGeometry(w, h, lb.plate.depth),
    [side, side, side, side, front, side]
  );
  mesh.userData = { w, h, texture: tex };
  return mesh;
}

function edgePoint(edge, t, L) {
  const x = -L / 2 + Math.min(1, Math.max(0, t)) * L;
  const hy = BAR_HEIGHT / 2, hz = BAR_DEPTH / 2;
  switch (edge) {
    case 'top-back':      return new THREE.Vector3(x,  hy, -hz);
    case 'bottom-front':  return new THREE.Vector3(x, -hy,  hz);
    case 'bottom-back':   return new THREE.Vector3(x, -hy, -hz);
    case 'bottom':        return new THREE.Vector3(x, -hy,  hz);
    case 'top':
    case 'top-front':
    default:              return new THREE.Vector3(x,  hy,  hz);
  }
}

class GenomeCallout {
  constructor(options = {}) {
    this.config = mergeDefaults(CALLOUT_DEFAULTS, options);

    // The line and both points live in the tilted cuboid space.
    this.root = new THREE.Group();
    genomeGroup.add(this.root);

    // The text plate counter-rotates so it faces the camera, but stays a
    // thick 3D box at a real 3D position (no SVG, no DOM).
    this.labelHolder = new THREE.Group();
    this.root.add(this.labelHolder);

    calloutRegistry.push(this);
    this.update();
  }

  update(L) {
    const c = this.config;
    const len = L || fold(W).length3D;

    // Clear previous meshes.
    for (const child of [...this.root.children]) {
      if (child === this.labelHolder) continue;
      this.root.remove(child);
      child.traverse((o) => {
        if (o.geometry) o.geometry.dispose();
        if (o.material) {
          const mats = Array.isArray(o.material) ? o.material : [o.material];
          for (const m of mats) { if (m.map) m.map.dispose(); m.dispose(); }
        }
      });
    }
    for (const child of [...this.labelHolder.children]) {
      this.labelHolder.remove(child);
      child.traverse((o) => {
        if (o.geometry) o.geometry.dispose();
        if (o.material) {
          const mats = Array.isArray(o.material) ? o.material : [o.material];
          for (const m of mats) { if (m.map) m.map.dispose(); m.dispose(); }
        }
      });
    }

    this.root.visible = c.visible;

    const inner = edgePoint(c.inner.edge, c.inner.t, len);
    let dir = c.outer.direction === 'down' ? -1 : 1;
    // An outer point must be OUTSIDE: from a bottom edge, "up" would land
    // back inside, so flip it to down (and vice versa for a top edge).
    if (inner.y < 0 && dir > 0) dir = -1;
    if (inner.y > 0 && dir < 0) dir = 1;
    const off = Math.abs(c.outer.offset);
    const outer = inner.clone().add(new THREE.Vector3(0, dir * off, 0));

    this.root.add(makeLine(inner, outer, c.line));

    const pi = makePoint(c.inner); pi.position.copy(inner); this.root.add(pi);
    const po = makePoint(c.outer); po.position.copy(outer); this.root.add(po);

    const plate = makeLabelPlate(c);
    const plateShift = c.label.gap + plate.userData.h / 2;
    this.labelHolder.position.copy(outer).add(new THREE.Vector3(0, dir * plateShift, 0));
    // Cancel the parent tilt for readability; the box still has real depth.
    this.labelHolder.quaternion.copy(genomeGroup.quaternion).invert();
    this.labelHolder.add(plate);
  }

  setConfig(patch) {
    this.config = mergeDefaults(this.config, patch);
    this.update();
    return this;
  }
  show() { return this.setConfig({ visible: true }); }
  hide() { return this.setConfig({ visible: false }); }
  destroy() {
    genomeGroup.remove(this.root);
    const i = calloutRegistry.indexOf(this);
    if (i >= 0) calloutRegistry.splice(i, 1);
  }
}

// ---- First configuration object: ONE object, ONE instance -------------
// Clone it and change fields, then new it again for more callouts.
const calloutConfig = {
  id: 'a475v-demo',
  inner: {
    edge: 'top-front',
    t: (22986 - 1) / GENOME_LENGTH,   // S:A475V / C22986T inside the S CDS
    radius: 7,
    shape: 'sphere',
    fill: '#e0554e',
    outline: { color: '#ffffff', width: 2.5 },
  },
  outer: {
    direction: 'up',
    offset: 96,
    radius: 7,
    shape: 'diamond',
    fill: '#26c6da',
    outline: { color: '#ffffff', width: 2.5 },
  },
  line: { color: '#9fb3c8', width: 3, dash: [10, 6], opacity: 0.95 },
  label: {
    text: 'S:A475V  C22986T',
    fontSize: 30,                    // 30 px initial size, as requested
    fontWeight: 700,
    color: '#f2f7ff',
  },
};

const demoCallout = new GenomeCallout(calloutConfig);

// ---- Render loop + resize ---------------------------------------------
function rebuild() {
  const f = fold(W);
  genomeGroup.position.set(W / 2, H / 2, 0);
  const L = buildBar(f);
  buildMarginPlates(f);
  for (const c of calloutRegistry) c.update(L);
}

function animate() {
  requestAnimationFrame(animate);
  renderer.render(scene, camera);
}

function onResize() {
  W = window.innerWidth;
  H = window.innerHeight;
  camera.left = 0; camera.right = W; camera.top = H; camera.bottom = 0;
  camera.updateProjectionMatrix();
  renderer.setSize(W, H);
  keyLight.position.set(-0.4 * W, 0.6 * H, 800);
  fillLight.position.set(0.7 * W, -0.3 * H, 500);
  rebuild();
}

window.addEventListener('resize', onResize);
rebuild();
animate();
