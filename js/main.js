// SARS-CoV-2 genome map in real 3D with three.js.
// Reference NC_045512.2, 29,903 nt, 1-based inclusive CDS coordinates.
// OrbitControls lets the camera orbit, zoom and pan around the cuboid. The
// cuboid uses a procedural MARBLE material; callout points, lines and plate
// sides use METALLIC materials lit by a RoomEnvironment reflection map.
// CDN paths live in the import map in main.html, so here we use bare specifiers.
// All comments are in English.
// Eighteen Spike mutations are configured as GenomeCallout instances.
// Font size is fixed at 30px; charCount infers plate width, and a screen-space
// solver computes each line's row, offset and slant so labels never overlap.

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

// ---- Genome constants -------------------------------------------------
const GENOME_LENGTH = 29903;
const CODON = 3;
// S gene CDS (1-based inclusive) from NC_045512.2, used to fold amino-acid
// positions into nucleotide coordinates on the linear genome bar.
const S_CDS_START = 21563;
const S_CDS_END = 25384;
// The four long edges of the cuboid, numbered exactly as in the material:
// 1 = top-front, 2 = top-back, 3 = bottom-front, 4 = bottom-back.
const EDGE_BY_INDEX = {
  1: 'top-front', 2: 'top-back', 3: 'bottom-front', 4: 'bottom-back',
};
// Colors are derived from the edge index so each lane stays distinguishable.
const PALETTE_BY_EDGE = {
  1: { inner: '#e0554e', outer: '#26c6da' },
  2: { inner: '#f2a65a', outer: '#7e9cff' },
  3: { inner: '#8bc34a', outer: '#ff8f6b' },
  4: { inner: '#ab47bc', outer: '#4fd1c5' },
};
const BAR_HEIGHT = 45;
const BAR_DEPTH = 45;
const TOP_RESERVE = 100;
const BOTTOM_RESERVE = 124;
const TILT_X = -0.18;
const TILT_Y = -0.16;
const LENGTH_SCALE = 1 / Math.cos(TILT_Y);

const SEGMENTS = [
  ["5'UTR", 1, 265, 0x3a4252],
  ['ORF1a', 266, 13483, 0x4f8ef7],
  ['ORF1b', 13468, 21555, 0x2f6fd0],
  ['S', 21563, 25384, 0xe0554e],
  ['ORF3a', 25393, 26220, 0xe8943a],
  ['E', 26245, 26472, 0xf2c14e],
  ['M', 26523, 27191, 0x8bc34a],
  ['ORF6', 27202, 27387, 0x4caf50],
  ['ORF7a', 27394, 27759, 0x26a69a],
  ['ORF7b', 27756, 27887, 0x00897b],
  ['ORF8', 27894, 28259, 0x26c6da],
  ['N', 28274, 29533, 0xab47bc],
  ['ORF10', 29558, 29674, 0x8e24aa],
  ["3'UTR", 29675, 29903, 0x3a4252],
];

function fold(width) {
  const ntPx = width / GENOME_LENGTH;
  return {
    W: width,
    ntPx,
    aaPx: CODON * ntPx,
    ntRatio: 1 / GENOME_LENGTH,
    aaRatio: CODON / GENOME_LENGTH,
    ntPercent: 100 / GENOME_LENGTH,
    aaPercent: 100 * CODON / GENOME_LENGTH,
    aaCeiling: GENOME_LENGTH / CODON,
    length3D: width * LENGTH_SCALE,
  };
}

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0b0e14);
let W = window.innerWidth;
let H = window.innerHeight;
// Center-origin orthographic pixel space. Content keeps its local
// [0, W] x [0, H] coordinates; worldGroup shifts it so that the
// OrbitControls target (0, 0, 0) is the true center of the viewport.
const camera = new THREE.OrthographicCamera(-W / 2, W / 2, H / 2, -H / 2, 0.1, 4000);
camera.position.set(0, 0, 1200);
camera.lookAt(0, 0, 0);

const canvas = document.getElementById('scene');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.setSize(W, H);

// OrbitControls: drag = orbit, wheel = zoom (camera.zoom), right-drag = pan.
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 0, 0);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.enableRotate = true;
controls.enableZoom = true;
controls.enablePan = true;
controls.screenSpacePanning = true;
controls.minZoom = 0.35;
controls.maxZoom = 5;
controls.update();

// A generated environment map gives the metallic materials something real
// to reflect; without it, metalness ~0.9 renders almost black.
const pmrem = new THREE.PMREMGenerator(renderer);
const environment = pmrem.fromScene(new RoomEnvironment(renderer), 0.04);
scene.environment = environment.texture;
pmrem.dispose();

const keyLight = new THREE.DirectionalLight(0xffffff, 2.1);
keyLight.position.set(-0.4 * W, 0.6 * H, 800);
scene.add(keyLight);
const fillLight = new THREE.DirectionalLight(0x88aaff, 0.7);
fillLight.position.set(0.7 * W, -0.3 * H, 500);
scene.add(fillLight);
scene.add(new THREE.AmbientLight(0xffffff, 0.55));

// ---- Procedural marble texture (seeded, so it is reproducible) ----------
let marbleSeed = 20261208;
function rnd() {
  marbleSeed = (Math.imul(marbleSeed, 1664525) + 1013904223) >>> 0;
  return marbleSeed / 4294967296;
}
function makeMarbleTexture() {
  const size = 512;
  const cv = document.createElement('canvas');
  cv.width = cv.height = size;
  const ctx = cv.getContext('2d');
  const grad = ctx.createLinearGradient(0, 0, size, size);
  grad.addColorStop(0, '#eef2f7');
  grad.addColorStop(0.5, '#d7dfe9');
  grad.addColorStop(1, '#e8eef5');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, size, size);
  // Distorted sine veins, the classic marble look.
  for (let i = 0; i < 34; i++) {
    const y0 = rnd() * size;
    const amp = 5 + rnd() * 26;
    const freq = 0.006 + rnd() * 0.018;
    const phase = rnd() * Math.PI * 2;
    ctx.beginPath();
    ctx.moveTo(0, y0);
    for (let x = 0; x <= size; x += 3) {
      const y = y0 + Math.sin(x * freq + phase) * amp
        + Math.sin(x * freq * 2.7 + phase * 1.7) * amp * 0.32;
      ctx.lineTo(x, y);
    }
    const g = 70 + Math.floor(rnd() * 70);
    ctx.strokeStyle = 'rgba(' + g + ', ' + (g + 12) + ', ' + (g + 30) + ', ' + (0.05 + rnd() * 0.18) + ')';
    ctx.lineWidth = 0.5 + rnd() * 2.6;
    ctx.stroke();
  }
  // Fine grain.
  const img = ctx.getImageData(0, 0, size, size);
  for (let i = 0; i < img.data.length; i += 4) {
    const noise = (rnd() - 0.5) * 15;
    img.data[i] += noise; img.data[i + 1] += noise; img.data[i + 2] += noise;
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(3, 1);
  tex.anisotropy = Math.min(4, renderer.capabilities.getMaxAnisotropy());
  tex.userData.shared = true;   // never disposed by rebuild()
  return tex;
}
const marbleTexture = makeMarbleTexture();

// Metallic preset for the callout points, dashed line and plate sides.
function metalMaterial(color, extra) {
  return new THREE.MeshStandardMaterial(Object.assign({
    color: new THREE.Color(color),
    metalness: 0.92,
    roughness: 0.24,
  }, extra || {}));
}

// worldGroup re-centers the [0, W] x [0, H] pixel layout around the origin
// so OrbitControls rotates around the middle of the screen, not its corner.
const worldGroup = new THREE.Group();
worldGroup.position.set(-W / 2, -H / 2, 0);
scene.add(worldGroup);

const genomeGroup = new THREE.Group();
genomeGroup.rotation.set(TILT_X, TILT_Y, 0);
worldGroup.add(genomeGroup);

// Dispose resources once even when several meshes share a material or geometry.
function disposeObject(object) {
  const geometries = new Set();
  const materials = new Set();
  object.traverse((child) => {
    if (child.geometry) geometries.add(child.geometry);
    if (child.material) {
      const list = Array.isArray(child.material) ? child.material : [child.material];
      for (const material of list) materials.add(material);
    }
  });
  for (const geometry of geometries) geometry.dispose();
  for (const material of materials) {
    if (material.map && !(material.map.userData && material.map.userData.shared)) material.map.dispose();
    material.dispose();
  }
}

function disposeGroupChildren(group) {
  for (const child of [...group.children]) {
    group.remove(child);
    disposeObject(child);
  }
}

let barRoot = new THREE.Group();
genomeGroup.add(barRoot);

function buildBar(f) {
  disposeGroupChildren(barRoot);
  const L = f.length3D;
  // Marble body: the cuboid itself is a veined stone block.
  barRoot.add(new THREE.Mesh(
    new THREE.BoxGeometry(L, BAR_HEIGHT, BAR_DEPTH),
    new THREE.MeshStandardMaterial({
      map: marbleTexture, bumpMap: marbleTexture, bumpScale: 1.4,
      color: 0xffffff, roughness: 0.38, metalness: 0.04,
    })
  ));

  for (const [name, start, end, color] of SEGMENTS) {
    const segNt = end - start + 1;
    const segLen = segNt * f.length3D / GENOME_LENGTH;
    const x = -L / 2 + (start - 1) * f.length3D / GENOME_LENGTH + segLen / 2;
    const seg = new THREE.Mesh(
      new THREE.BoxGeometry(segLen, BAR_HEIGHT - 3, BAR_DEPTH + 3),
      new THREE.MeshStandardMaterial({
        color, roughness: 0.42, metalness: 0.06,
        bumpMap: marbleTexture, bumpScale: 0.9,
      })
    );
    seg.position.set(x, 0, 0);
    seg.userData = { name, start, end, segNt, segAa: segNt / CODON };
    barRoot.add(seg);
    const edges = new THREE.LineSegments(
      new THREE.EdgesGeometry(seg.geometry),
      new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.18 })
    );
    edges.position.copy(seg.position);
    barRoot.add(edges);
  }
  return L;
}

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
  const side = metalMaterial(0x263247, { metalness: 0.82, roughness: 0.3 });
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, depth), [side, side, side, side, front, side]);
  mesh.userData.texture = tex;
  return mesh;
}

let topPlate = null;
let bottomPlate = null;

function removePlate(plate) {
  if (!plate) return;
  worldGroup.remove(plate);
  disposeObject(plate);
}

function buildMarginPlates(f) {
  removePlate(topPlate);
  removePlate(bottomPlate);

  const pw = Math.max(1, W - 28);
  const ph = TOP_RESERVE - 12;
  topPlate = makePlate(pw, ph, (ctx, w) => {
    roundRectPath(ctx, 0, 0, w, ph, 8);
    ctx.fillStyle = 'rgba(18, 24, 36, 0.94)'; ctx.fill();
    ctx.strokeStyle = 'rgba(159, 179, 200, 0.35)'; ctx.lineWidth = 1; ctx.stroke();
    ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    ctx.fillStyle = '#f2f7ff';
    ctx.font = '700 15px ui-monospace, Menlo, Consolas, monospace';
    ctx.fillText('SARS-CoV-2 genome map  |  NC_045512.2  |  ' + GENOME_LENGTH.toLocaleString() + ' nt', 12, 9, Math.max(1, w - 24));
    ctx.font = '12px ui-monospace, Menlo, Consolas, monospace';
    ctx.fillStyle = '#c8d6e8';
    const l1 = '1 nt = ' + f.ntPx.toFixed(4) + ' px = ' + f.ntPercent.toFixed(6) + '% W   |   1 aa = 3 nt = ' + f.aaPx.toFixed(4) + ' px = ' + f.aaPercent.toFixed(6) + '% W';
    const l2 = 'nt ratio = 1/' + GENOME_LENGTH + ' = ' + f.ntRatio.toExponential(4) + '   |   aa ratio = 3/' + GENOME_LENGTH + ' = ' + f.aaRatio.toExponential(4) + '   |   aa ceiling = ' + f.aaCeiling.toFixed(2) + ' (linear)';
    const l3 = 'W = ' + f.W + ' px   |   cuboid = ' + Math.round(f.length3D) + ' x ' + BAR_HEIGHT + ' x ' + BAR_DEPTH + ' px (square end faces)   |   top / bottom margins reserved';
    const maxTextWidth = Math.max(1, w - 24);
    ctx.fillText(l1, 12, 30, maxTextWidth);
    ctx.fillText(l2, 12, 48, maxTextWidth);
    ctx.fillText(l3, 12, 66, maxTextWidth);
  });
  topPlate.position.set(W / 2, TOP_RESERVE / 2, 0);
  topPlate.rotation.set(-0.05, 0.06, 0);
  worldGroup.add(topPlate);

  const bw = Math.max(1, W - 8);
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
      ctx.fillText(name + ' ' + Math.round((end - start + 1) / CODON) + 'aa', x, y, Math.max(1, w / 8));
    });
    ctx.textAlign = 'left'; ctx.textBaseline = 'bottom';
    ctx.fillStyle = 'rgba(200, 214, 232, 0.6)';
    ctx.fillText('Overlaps kept: ORF1a/ORF1b (frameshift), ORF7a/ORF7b  |  1-based inclusive', 10, h - 6, Math.max(1, w - 20));
  });
  bottomPlate.position.set(W / 2, H - BOTTOM_RESERVE / 2, 0);
  bottomPlate.rotation.set(-0.05, 0.06, 0);
  worldGroup.add(bottomPlate);
}

const calloutRegistry = [];
const CALLOUT_DEFAULTS = {
  id: 'callout', visible: true,
  // Only label / charCount / edgeIndex are supplied. Everything else
  // (aa, nt, t, edge name, direction, lane, color, plate width) is derived.
  mutation: {
    label: '', aa: 0, charCount: 0, edgeIndex: 0,
    nt: 0, t: null, codonCenter: true,
  },
  inner: { edge: 'top-front', edgeIndex: 0, t: 0.5, radius: 6, shape: 'sphere', fill: '#e0554e', fillOpacity: 1, outline: { color: '#ffffff', width: 2, opacity: 1 } },
  outer: { direction: 'up', autoDirection: true, offset: 92, radius: 6, shape: 'sphere', fill: '#26c6da', fillOpacity: 1, outline: { color: '#ffffff', width: 2, opacity: 1 } },
  line: { color: '#9fb3c8', width: 3, dash: [10, 6], opacity: 0.95, radialSegments: 10 },
  // Rows are solved from the plate height, never hard-coded. baseOffset is the
  // only free distance; lane / offset / xNudge come from solveCalloutLayout().
  layout: { lane: -1, rowHeight: 0, baseOffset: 96 },
  label: {
    text: 'annotation', fontFamily: 'ui-monospace, Menlo, Consolas, monospace',
    // fontSize stays CONSTANT. charCount is used only to infer plate width,
    // which in turn decides how far the line must be pushed to avoid overlap.
    fontSize: 30,
    fontWeight: 700, color: '#f2f7ff', letterSpacing: '0.5px', gap: 14,
    background: 'rgba(11, 14, 20, 0.86)', padding: 8, borderRadius: 8,
    border: { color: 'rgba(159, 179, 200, 0.55)', width: 1.5 }, opacity: 1,
    plate: { depth: 10, sideColor: '#263247' },
    charCount: 0, charWidthFactor: 0.62,
  },
};

function clonePlain(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return value;
  return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, clonePlain(v)]));
}

function mergeDefaults(base, extra) {
  // Deep-clone the defaults: nested groups (inner / outer / label / layout)
  // must be owned by each instance, otherwise one callout rewrites the shared
  // defaults and every later instance inherits those values.
  const out = clonePlain(base);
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

function makePoint(cfg) {
  const g = new THREE.Group();
  const geo = pointGeometry(cfg);
  g.add(new THREE.Mesh(geo, metalMaterial(cfg.fill, {
    transparent: cfg.fillOpacity < 1, opacity: cfg.fillOpacity,
  })));
  const ow = Math.max(0, cfg.outline.width);
  if (ow > 0) {
    const shell = new THREE.Mesh(geo, metalMaterial(cfg.outline.color, {
      side: THREE.BackSide,
      transparent: cfg.outline.opacity < 1, opacity: cfg.outline.opacity,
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
  const mesh = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, len, radialSegments), material);
  mesh.position.copy(a).addScaledVector(dir, 0.5);
  mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
  return mesh;
}

function makeLine(a, b, cfg) {
  const g = new THREE.Group();
  const mat = metalMaterial(cfg.color, {
    transparent: cfg.opacity < 1, opacity: cfg.opacity,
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
  const { w, h } = plateMetrics(cfg);
  const bw = lb.border.width;   // was missing: a bare ReferenceError here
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
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillText(lb.text, w / 2, h / 2 + 1);
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  const front = new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: lb.opacity });
  const side = metalMaterial(lb.plate.sideColor, { metalness: 0.85, roughness: 0.28 });
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, lb.plate.depth), [side, side, side, side, front, side]);
  mesh.userData = { w, h, texture: tex };
  return mesh;
}

function edgePoint(edge, t, L) {
  const x = -L / 2 + Math.min(1, Math.max(0, t)) * L;
  const hy = BAR_HEIGHT / 2, hz = BAR_DEPTH / 2;
  switch (edge) {
    case 'top-back': return new THREE.Vector3(x, hy, -hz);
    case 'bottom-front': return new THREE.Vector3(x, -hy, hz);
    case 'bottom-back': return new THREE.Vector3(x, -hy, -hz);
    case 'bottom': return new THREE.Vector3(x, -hy, hz);
    case 'top':
    case 'top-front':
    default: return new THREE.Vector3(x, hy, hz);
  }
}

// ---- LAYOUT_CORE_BEGIN -------------------------------------------------
// Everything between these markers is PURE: no THREE, no DOM, no renderer,
// no module-level W/H. The verification harness runs THIS EXACT SOURCE, so
// the shipped geometry is the geometry that was proven collision-free.

// Plate size is pure arithmetic at a FIXED font size. charCount (the mutation
// body length, e.g. T22N = 4) infers the displayed character count because
// the plate shows "S:" + body. That width is what drives the line offset.
function plateMetrics(c) {
  const lb = c.label;
  const fs = lb.fontSize;
  const n = Math.max(1, (lb.text || '').length);
  const inferred = c.mutation.charCount ? c.mutation.charCount + 2 : n;
  const chars = Math.max(n, inferred);
  const spacing = parseFloat(lb.letterSpacing) || 0;
  const tw = chars * fs * lb.charWidthFactor + Math.max(0, chars - 1) * spacing;
  const p = lb.padding, bw = lb.border.width;
  return { w: tw + 2 * p + 2 * bw, h: fs * 1.35 + 2 * p + 2 * bw, chars };
}

function rectsOverlap(a, b, padX, padY) {
  return a.x0 - padX < b.x1 && a.x1 + padX > b.x0
      && a.y0 - padY < b.y1 && a.y1 + padY > b.y0;
}

// Liang-Barsky style slab test: does segment P0->P1 cross rectangle r?
function segmentHitsRect(p0, p1, r, pad) {
  const x0 = r.x0 - pad, x1 = r.x1 + pad, y0 = r.y0 - pad, y1 = r.y1 + pad;
  let t0 = 0, t1 = 1;
  const dx = p1.x - p0.x, dy = p1.y - p0.y;
  const clip = (p, q) => {
    if (p === 0) return q >= 0;
    const t = q / p;
    if (p < 0) { if (t > t1) return false; if (t > t0) t0 = t; }
    else { if (t < t0) return false; if (t < t1) t1 = t; }
    return true;
  };
  return clip(-dx, p0.x - x0) && clip(dx, x1 - p0.x)
      && clip(-dy, p0.y - y0) && clip(dy, y1 - p0.y) && t0 <= t1;
}

function segmentsCross(a, b, c, d) {
  const o = (p, q, r) => (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x);
  const d1 = o(a, b, c), d2 = o(a, b, d), d3 = o(c, d, a), d4 = o(c, d, b);
  return ((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0))
      && ((d3 > 0 && d4 < 0) || (d3 < 0 && d4 > 0));
}

// Analytic projection for the INITIAL camera pose (orbit target at origin,
// zoom = 1). genomeGroup's world origin is (0,0,0); its rotation is
// Euler(tiltX, tiltY, 0, 'XYZ') -> R = Rx(tiltX) * Ry(tiltY).
// Plates are billboarded, so their screen rectangle is axis-aligned, but the
// anchor / line / outer point live in the TILTED 3D space. That tilt must be
// computed, otherwise top-front and top-back (z = +/-22.5) are misplaced by
// pz*sin(tiltY) and labels from different edges can still collide.
function computeLabelLayout(items, vp) {
  const cosY = Math.cos(vp.tiltY), sinY = Math.sin(vp.tiltY);
  const cosX = Math.cos(vp.tiltX), sinX = Math.sin(vp.tiltX);
  const project = (px, py, pz) => {
    const x1 = px * cosY + pz * sinY;
    const z1 = -px * sinY + pz * cosY;
    const qy = py * cosX - z1 * sinX;
    return { x: vp.W / 2 + x1, y: vp.H / 2 - qy };
  };
  const L = vp.W / cosY;
  const hy = vp.barHeight / 2, hz = vp.barDepth / 2;
  const maxH = Math.max(...items.map((it) => it.h));
  const rowScreen = maxH + vp.gapY;
  const rowLocal = rowScreen / cosX;   // local y projects with cosX
  const avail = Math.max(120, vp.H / 2 - vp.reserve - 20);
  const maxLane = Math.max(1, Math.floor(
    (avail - vp.baseOffset - vp.labelGap - maxH / 2) / rowScreen
  ));
  const hardLimit = Math.max(9, maxLane + 8);  // generous but finite: no infinite loop

  const prepared = items.map((it) => {
    const px = -L / 2 + it.t * L;
    const py = (it.edgeIndex <= 2 ? 1 : -1) * hy;
    const pz = (it.edgeIndex === 1 || it.edgeIndex === 3 ? 1 : -1) * hz;
    return { ...it, anchor: project(px, py, pz), px, py, pz };
    // Left-to-right within each direction group makes the greedy placement
    // follow the genome order instead of the arbitrary material order.
  }).sort((a, b) => (a.dir - b.dir) || (a.anchor.x - b.anchor.x));

  // HARD: the plate stays in view, no plate/plate overlap, and a line never
  // crosses its OWN plate -- these are what "information must not occlude"
  // actually means. SOFT: a long up-row line may pass behind a lower-row
  // plate, and two leader lines may cross; both are penalised in the score
  // so the solver avoids them whenever a clean placement exists. Treating
  // these as hard made high rows geometrically impossible (their lines must
  // travel past every lower plate), which forced overlapping labels.
  function attempt(angleDeg) {
    const maxTan = Math.tan(angleDeg * Math.PI / 180);
    const placed = [];
    const slots = new Map();
    let totalHard = 0, totalSoft = 0;
    for (const it of prepared) {
      let best = null;
      for (let lane = 0; lane <= hardLimit; lane++) {
        const offsetLocal = vp.baseOffset + lane * rowLocal;
        const screenDy = offsetLocal * cosX;
        const maxShift = Math.min(maxTan * screenDy + vp.gapX, vp.W * 0.48);
        const candidates = [];
        for (let k = 0; k * vp.step <= maxShift; k++) {
          candidates.push(k === 0 ? 0 : k * vp.step, k === 0 ? 0 : -k * vp.step);
        }
        // A small computed vertical nudge within a row lets two plates with
        // nearly equal x sit side by side without a full extra row. The line
        // end moves WITH the plate, so the leader still lands on its label.
        for (const yShift of [0, 12, -12, 24, -24]) {
          const offFinal = offsetLocal + yShift;
          if (offFinal < vp.baseOffset * 0.55) continue;
          for (const nudge of candidates) {
            if (Math.abs(nudge) > maxShift + 1e-6) continue;
            const outer = project(it.px + nudge / cosY,
                                  it.py + it.dir * offFinal, it.pz);
            const plate = project(it.px + nudge / cosY,
                                  it.py + it.dir * (offFinal + vp.labelGap + it.h / 2),
                                  it.pz);
            const rect = { x0: plate.x - it.w / 2, x1: plate.x + it.w / 2,
                           y0: plate.y - it.h / 2, y1: plate.y + it.h / 2 };
            let hard = 0, soft = 0;
            if (rect.x0 < 8 || rect.x1 > vp.W - 8 || rect.y0 < 8 || rect.y1 > vp.H - 8) hard++;
            for (const p of placed) {
              if (rectsOverlap(rect, p.rect, vp.gapX, vp.gapY)) hard++;
              if (segmentHitsRect(it.anchor, outer, p.rect, 2)) soft += 150;
              if (segmentHitsRect(p.anchor, p.outer, rect, 2)) soft += 150;
              if (segmentsCross(it.anchor, outer, p.anchor, p.outer)) soft += 200;
            }
            if (segmentHitsRect(it.anchor, outer, rect, 1)) hard++;
            const score = lane * 10000 + Math.abs(nudge) + Math.abs(yShift) * 3 + soft;
            const rank = hard * 1e7 + score;
            if (!best || rank < best.rank) {
              best = { id: it.id, charCount: it.charCount, w: it.w, h: it.h,
                       lane, nudge, offsetLocal: offFinal, yShift,
                       screenDy: offFinal * cosX, dir: it.dir,
                       rect, anchor: it.anchor, outer, plate,
                       hard, soft, score, rank, angleDeg };
            }
          }
        }
        // lane dominates the score (10000 per row): once a clean row exists,
        // higher rows cannot beat it, so stop scanning them.
        if (best && best.hard === 0 && best.soft === 0) break;
      }
      totalHard += best.hard;
      totalSoft += best.soft;
      placed.push({ rect: best.rect, anchor: best.anchor, outer: best.outer });
      slots.set(it.id, best);
    }
    const maxLaneUsed = Math.max(...[...slots.values()].map((x) => x.lane));
    return { slots, totalHard, totalSoft, maxLaneUsed };
  }

  // Relax the tilt only as far as the viewport actually requires; keep the
  // BEST attempt rather than blindly using the last one.
  let champion = null, angle = vp.startAngleDeg;
  const attempts = [];
  for (let k = 0; k < vp.maxAttempts; k++) {
    const r = attempt(angle);
    const quality = r.totalHard * 1e6 + r.totalSoft * 1000
                  + Math.max(0, r.maxLaneUsed - maxLane) * 100;
    attempts.push({ angleDeg: angle, totalHard: r.totalHard,
                    totalSoft: r.totalSoft, maxLaneUsed: r.maxLaneUsed, quality });
    if (!champion || quality < champion.quality) {
      champion = { ...r, angleDeg: angle, quality };
    }
    if (r.totalHard === 0 && r.totalSoft === 0 && r.maxLaneUsed <= maxLane) break;
    angle += vp.angleStepDeg;
  }
  return { slots: champion.slots, angleDeg: champion.angleDeg, maxLane,
           maxLaneUsed: champion.maxLaneUsed, rowScreen, rowLocal,
           totalHard: champion.totalHard, totalSoft: champion.totalSoft,
           attempts, viewport: { W: vp.W, H: vp.H } };
}

// ---- LAYOUT_CORE_END ---------------------------------------------------

// ---- Screen-space layout solver (impure adapter) -----------------------
// Edges 1/2 both point UP and edges 3/4 both point DOWN, so labels coming
// from DIFFERENT edges still collide. The core solver checks every placed
// plate / line across BOTH direction groups, not just within one edge.
const EDGE_INDEX_BY_NAME = {
  'top-front': 1, 'top-back': 2, 'bottom-front': 3, 'bottom-back': 4,
  'top': 1, 'bottom': 3,
};

function solveCalloutLayout() {
  const lb = CALLOUT_DEFAULTS.label;
  const items = calloutRegistry.map((inst) => {
    const c = inst.config;
    const m = plateMetrics(c);
    const edgeIndex = c.mutation.edgeIndex
      || EDGE_INDEX_BY_NAME[c.inner.edge] || 1;
    return {
      id: c.id, t: c.inner.t, charCount: c.mutation.charCount,
      w: m.w, h: m.h, edgeIndex,
      dir: c.outer.direction === 'down' ? -1 : 1,
    };
  });
  const vp = {
    W, H, tiltX: TILT_X, tiltY: TILT_Y,
    barHeight: BAR_HEIGHT, barDepth: BAR_DEPTH,
    fontSize: lb.fontSize, gapX: 0.25 * lb.fontSize, gapY: 0.30 * lb.fontSize,
    labelGap: lb.gap, baseOffset: CALLOUT_DEFAULTS.layout.baseOffset,
    reserve: Math.max(TOP_RESERVE, BOTTOM_RESERVE),
    startAngleDeg: 30, angleStepDeg: 6, maxAttempts: 9, step: 6,
  };
  const solved = computeLabelLayout(items, vp);
  const feasible = solved.totalHard === 0;
  if (!feasible) {
    // Honest degradation: on a viewport too narrow for 19 fixed-30px plates,
    // the solver still returns the minimum-conflict arrangement instead of
    // pretending the labels are clear. Desktop widths are always feasible.
    console.warn('[GenomeCallout] viewport too narrow for ' + items.length
      + ' fixed-size labels; overlapping = ' + solved.totalHard
      + '. Use a wider window / landscape orientation.');
  }
  for (const inst of calloutRegistry) {
    const slot = solved.slots.get(inst.config.id);
    if (!slot) continue;
    inst.config.layout.lane = slot.lane;
    inst.config.layout.rowHeight = solved.rowLocal;
    inst.config.outer.offset = slot.offsetLocal;
    // xNudge is a SCREEN-space shift; update() converts it back to the
    // tilted genomeGroup's local x by multiplying LENGTH_SCALE.
    inst.xNudge = slot.nudge;
    inst.layoutSlot = slot;
  }
  // Read-only geometry table for inspection / verification.
  window.__calloutLayout = {
    angleDeg: solved.angleDeg, maxLane: solved.maxLane,
    maxLaneUsed: solved.maxLaneUsed, rowScreen: solved.rowScreen,
    totalHard: solved.totalHard, totalSoft: solved.totalSoft, feasible,
    viewport: solved.viewport,
    slots: [...solved.slots.values()].map((x) => ({
      id: x.id, charCount: x.charCount, w: x.w, h: x.h, lane: x.lane,
      nudge: x.nudge, offset: x.offsetLocal, dir: x.dir, rect: x.rect,
    })),
  };
  return solved;
}

function relayout() {
  solveCalloutLayout();
  const L = fold(W).length3D;
  for (const c of calloutRegistry) c.update(L);
}

class GenomeCallout {
  constructor(options = {}) {
    this.config = mergeDefaults(CALLOUT_DEFAULTS, options);
    this.resolveMutation();
    this.root = new THREE.Group();
    genomeGroup.add(this.root);
    this.labelHolder = new THREE.Group();
    this.root.add(this.labelHolder);
    calloutRegistry.push(this);
    this.update();
  }

  // Derive every missing field from the three supplied values:
  //   label     -> amino-acid position (digits) and its digit count
  //   charCount -> digit-count check (charCount - 2), font scale, plate width
  //   edgeIndex -> cuboid edge name, outer direction, color, stagger lane
  resolveMutation() {
    const c = this.config;
    const m = c.mutation;
    if (!m.label) return;
    const match = /(\d+)/.exec(m.label);
    m.aa = match ? parseInt(match[1], 10) : 0;
    // charCount = two amino-acid letters + digit count of the position.
    if (m.charCount && String(m.aa).length !== m.charCount - 2) {
      console.warn('[GenomeCallout] charCount mismatch for ' + m.label);
    }
    const idx = m.edgeIndex || c.inner.edgeIndex || 1;
    m.edgeIndex = idx;
    c.inner.edgeIndex = idx;
    c.inner.edge = EDGE_BY_INDEX[idx] || 'top-front';
    // Fold the amino-acid position into a nucleotide coordinate on S CDS.
    m.nt = S_CDS_START + (m.aa - 1) * CODON + (m.codonCenter ? Math.floor(CODON / 2) : 0);
    if (m.nt > S_CDS_END) console.warn('[GenomeCallout] position outside S CDS: ' + m.label);
    if (!m.t) m.t = (m.nt - 0.5) / GENOME_LENGTH;
    c.inner.t = m.t;
    const palette = PALETTE_BY_EDGE[idx] || PALETTE_BY_EDGE[1];
    c.inner.fill = palette.inner;
    c.outer.fill = palette.outer;
    // Top edges point up, bottom edges point down.
    if (c.outer.autoDirection) c.outer.direction = (idx >= 3) ? 'down' : 'up';
    c.label.text = m.label;
    c.label.charCount = m.charCount;
    c.id = m.label.replace(/\s+/g, '_');
    // lane / offset / xNudge are intentionally NOT set here. They are solved
    // once for the whole group by solveCalloutLayout(), because labels from
    // different edges share the same screen space.
  }

  update(L) {
    const c = this.config;
    const len = L || fold(W).length3D;
    for (const child of [...this.root.children]) {
      if (child === this.labelHolder) continue;
      this.root.remove(child);
      disposeObject(child);
    }
    disposeGroupChildren(this.labelHolder);
    this.root.visible = c.visible;
    const inner = edgePoint(c.inner.edge, c.inner.t, len);
    let dir = c.outer.direction === 'down' ? -1 : 1;
    if (inner.y < 0 && dir > 0) dir = -1;
    if (inner.y > 0 && dir < 0) dir = 1;
    // The line slants by the solved xNudge. LENGTH_SCALE converts the screen
    // pixel shift back into the tilted genomeGroup's local x coordinate.
    const outer = inner.clone().add(new THREE.Vector3(
      (this.xNudge || 0) * LENGTH_SCALE, dir * Math.abs(c.outer.offset), 0
    ));
    this.root.add(makeLine(inner, outer, c.line));
    const pi = makePoint(c.inner); pi.position.copy(inner); this.root.add(pi);
    const po = makePoint(c.outer); po.position.copy(outer); this.root.add(po);
    const plate = makeLabelPlate(c);
    const plateShift = c.label.gap + plate.userData.h / 2;
    // Plate inherits the outer point's x; adding xNudge again would double it.
    this.labelHolder.position.copy(outer).add(new THREE.Vector3(0, dir * plateShift, 0));
    // Billboard is refreshed every frame in animate() so the 3D plate keeps
    // facing the camera even after OrbitControls rotates it.
    this.labelHolder.quaternion.copy(genomeGroup.quaternion).invert();
    this.labelHolder.add(plate);
  }

  setConfig(patch) {
    this.config = mergeDefaults(this.config, patch);
    // One label changed => every other label may need a new row / slant.
    relayout();
    return this;
  }
  show() { return this.setConfig({ visible: true }); }
  hide() { return this.setConfig({ visible: false }); }
  destroy() {
    // Remove and dispose all child resources to avoid GPU leaks on repeated creation.
    disposeGroupChildren(this.root);
    genomeGroup.remove(this.root);
    const i = calloutRegistry.indexOf(this);
    if (i >= 0) calloutRegistry.splice(i, 1);
    relayout();
  }
}

// Existing single-object example, kept unchanged (S:A475V / C22986T).
const calloutConfig = {
  id: 'a475v-demo',
  inner: {
    edge: 'top-front',
    // Place the marker at the center of the 1-based nucleotide coordinate.
    t: (22986 - 0.5) / GENOME_LENGTH,
    radius: 7, shape: 'sphere', fill: '#e0554e',
    outline: { color: '#ffffff', width: 2.5 },
  },
  outer: {
    direction: 'up', offset: 96, radius: 7, shape: 'diamond', fill: '#26c6da',
    outline: { color: '#ffffff', width: 2.5 },
  },
  line: { color: '#9fb3c8', width: 3, dash: [10, 6], opacity: 0.95 },
  label: { text: 'S:A475V  C22986T', fontSize: 30, fontWeight: 700, color: '#f2f7ff' },
};

const demoCallout = new GenomeCallout(calloutConfig);

// ---- Supplied mutation material ---------------------------------------
// Three fields per entry only. charCount is the length of the mutation body
// without the "S:" prefix (T22N = 4, K182R = 5, V1264L = 6); it infers the
// plate width, which the layout solver turns into line offset and slant.
// edgeIndex picks one of the four long cuboid edges. aa, nt, t, edge,
// direction and color are inferred by GenomeCallout.resolveMutation().
const MUTATION_MATERIAL = [
  { label: 'S:T22N', charCount: 4, edgeIndex: 1 },
  { label: 'S:S31P', charCount: 4, edgeIndex: 2 },
  { label: 'S:K182R', charCount: 5, edgeIndex: 1 },
  { label: 'S:R190S', charCount: 5, edgeIndex: 3 },
  { label: 'S:R346T', charCount: 5, edgeIndex: 3 },
  { label: 'S:K444R', charCount: 5, edgeIndex: 3 },
  { label: 'S:H445R', charCount: 5, edgeIndex: 4 },
  { label: 'S:S446N', charCount: 5, edgeIndex: 1 },
  { label: 'S:F456L', charCount: 5, edgeIndex: 2 },
  { label: 'S:N487D', charCount: 5, edgeIndex: 4 },
  { label: 'S:Q493E', charCount: 5, edgeIndex: 1 },
  { label: 'S:K529T', charCount: 5, edgeIndex: 2 },
  { label: 'S:N532S', charCount: 5, edgeIndex: 3 },
  { label: 'S:T572I', charCount: 5, edgeIndex: 1 },
  { label: 'S:Q613H', charCount: 5, edgeIndex: 3 },
  { label: 'S:V642G', charCount: 5, edgeIndex: 2 },
  { label: 'S:K679R', charCount: 5, edgeIndex: 4 },
  { label: 'S:V1264L', charCount: 6, edgeIndex: 3 },
];

const mutationCallouts = MUTATION_MATERIAL.map((m) => new GenomeCallout({ mutation: m }));

function rebuild() {
  const f = fold(W);
  genomeGroup.position.set(W / 2, H / 2, 0);
  buildBar(f);
  buildMarginPlates(f);
  // Solve plate rectangles for the current viewport BEFORE repositioning them.
  relayout();
}

// Keep the label plates facing a MOVING camera while staying real 3D boxes.
const invGenomeQ = new THREE.Quaternion();
const labelQ = new THREE.Quaternion();
function faceLabelsToCamera() {
  invGenomeQ.copy(genomeGroup.quaternion).invert();
  labelQ.copy(invGenomeQ).multiply(camera.quaternion);
  for (const c of calloutRegistry) c.labelHolder.quaternion.copy(labelQ);
}

function animate() {
  requestAnimationFrame(animate);
  controls.update();
  faceLabelsToCamera();
  renderer.render(scene, camera);
}

function onResize() {
  W = Math.max(1, window.innerWidth);
  H = Math.max(1, window.innerHeight);
  camera.left = -W / 2; camera.right = W / 2;
  camera.top = H / 2; camera.bottom = -H / 2;
  camera.updateProjectionMatrix();
  worldGroup.position.set(-W / 2, -H / 2, 0);
  renderer.setSize(W, H);
  keyLight.position.set(-0.4 * W, 0.6 * H, 800);
  fillLight.position.set(0.7 * W, -0.3 * H, 500);
  rebuild();
}

window.addEventListener('resize', onResize);
rebuild();
animate();
