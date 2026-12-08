// SARS-CoV-2 genome map drawn with three.js.
// Replaces the rotating cube with one wide, flat box (the "genome bar"):
// width == screen width, height == 45 px, with top/bottom margins reserved
// for annotations. The whole 29,903-nt genome is folded onto that width.
// Reference: NC_045512.2; CDS coordinates read from the NCBI GenBank flat
// file via E-utilities on 2026-12-08. 1-based, inclusive. All comments EN.

import * as THREE from 'three';

// ---- Genome constants -------------------------------------------------
const GENOME_LENGTH = 29903;   // NC_045512.2, nucleotides (1-based)
const CODON = 3;               // one amino acid is encoded by 3 nucleotides
const BAR_HEIGHT = 45;         // px, requested "about 40 to 50 px"
const TOP_RESERVE = 100;       // px margin above the bar, for ratio labels
const BOTTOM_RESERVE = 124;    // px margin below the bar, for gene labels

// [name, start, end, color] - inclusive, 1-based, from NC_045512.2.
// Two overlaps are real: ORF1a/ORF1b share the ribosomal frameshift region
// (266..13483 and 13468..21555); ORF7a/ORF7b share 27756..27759.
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
// The genome is mapped linearly onto screen width W:
//   1 nt -> W / 29903 px        (ntRatio = 1 / 29903 of the screen)
//   1 aa -> 3 nt -> 3W / 29903 px (aaRatio = 3 / 29903 of the screen)
// aaCeiling = 29903 / 3 ~= 9967.7 is a LINEAR fold, not a real CDS count:
// UTRs, the frameshift and stop codons are not subtracted.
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
  };
}

// ---- three.js scaffold ------------------------------------------------
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0b0e14);

// OrthographicCamera in pixel space: one world unit == one CSS pixel.
// y grows upward, bottom = 0, top = H.
let W = window.innerWidth;
let H = window.innerHeight;
const camera = new THREE.OrthographicCamera(0, W, H, 0, -10, 10);

const canvas = document.getElementById('scene');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(W, H);

// Replaced the old PerspectiveCamera + DirectionalLight + AmbientLight:
// an unlit 2D map needs no lighting, so MeshBasicMaterial is used.
const genomeGroup = new THREE.Group();
scene.add(genomeGroup);

function clearGroup() {
  for (const child of [...genomeGroup.children]) {
    genomeGroup.remove(child);
    child.geometry.dispose();
    child.material.dispose();
  }
}

// A single wide, flat box: width == W, height == 45 px.
// Gene slices are thin flat boxes laid on top (slightly in front in z).
function buildBar() {
  clearGroup();
  const f = fold(W);
  const barY = H / 2;

  const base = new THREE.Mesh(
    new THREE.BoxGeometry(W, BAR_HEIGHT, 1),
    new THREE.MeshBasicMaterial({ color: 0x1b2230 })
  );
  base.position.set(W / 2, barY, 0);
  genomeGroup.add(base);

  for (const [name, start, end, color] of SEGMENTS) {
    const x0 = (start - 1) * f.ntPx;
    const segNt = end - start + 1;
    const segPx = segNt * f.ntPx;
    const seg = new THREE.Mesh(
      new THREE.BoxGeometry(segPx, BAR_HEIGHT - 4, 2),
      new THREE.MeshBasicMaterial({ color })
    );
    seg.position.set(x0 + segPx / 2, barY, 1);
    seg.userData = {
      name, start, end, segNt, segPx,
      segAa: segNt / CODON,
      segPct: 100 * segNt / GENOME_LENGTH,
    };
    genomeGroup.add(seg);
  }
  return f;
}

// ---- DOM overlay: the reserved margins carry the annotations ----------
// Created here so main.html / css/main.css stay untouched.
function makeOverlay() {
  let header = document.getElementById('genome-header');
  let footer = document.getElementById('genome-footer');
  if (!header) {
    header = document.createElement('div');
    header.id = 'genome-header';
    document.body.appendChild(header);
  }
  if (!footer) {
    footer = document.createElement('div');
    footer.id = 'genome-footer';
    document.body.appendChild(footer);
  }
  const common = 'position:fixed;left:0;width:100%;pointer-events:none;z-index:10;'
    + 'color:#dfe7f2;font-family:ui-monospace,Menlo,Consolas,monospace;box-sizing:border-box;';
  header.style.cssText = common + 'top:0;padding:10px 14px;';
  footer.style.cssText = common + 'bottom:0;padding:6px 0 10px;';
  return { header, footer };
}

function drawAnnotations(f) {
  const { header, footer } = makeOverlay();
  const barTop = H / 2 - BAR_HEIGHT / 2;
  const barBottom = H / 2 + BAR_HEIGHT / 2;

  header.style.height = Math.max(TOP_RESERVE, barTop) + 'px';
  header.innerHTML = `
    <div style="font-size:15px;font-weight:700;letter-spacing:.3px">
      SARS-CoV-2 genome map &middot; NC_045512.2 &middot; ${GENOME_LENGTH.toLocaleString()} nt
    </div>
    <div style="font-size:12px;opacity:.85;margin-top:6px;line-height:1.55">
      1 nt = ${f.ntPx.toFixed(4)} px = ${f.ntPercent.toFixed(6)}% of width
      &nbsp;|&nbsp; 1 aa = 3 nt = ${f.aaPx.toFixed(4)} px = ${f.aaPercent.toFixed(6)}% of width<br>
      nt fold ratio = 1/${GENOME_LENGTH} = ${f.ntRatio.toExponential(4)}
      &nbsp;|&nbsp; aa fold ratio = 3/${GENOME_LENGTH} = ${f.aaRatio.toExponential(4)}
      &nbsp;|&nbsp; aa ceiling = ${f.aaCeiling.toFixed(1)} (linear, UTRs not removed)<br>
      screen width W = ${f.W} px &nbsp;|&nbsp; bar = ${f.W} &times; ${BAR_HEIGHT} px
      &nbsp;|&nbsp; top / bottom margin reserved for labels
    </div>`;

  const ticks = [0, 5000, 10000, 15000, 20000, 25000, GENOME_LENGTH];
  let html = '<div style="position:relative;height:100%">';
  for (const t of ticks) {
    const left = (t / GENOME_LENGTH) * 100;
    html += `<div style="position:absolute;left:${left}%;top:0;transform:translateX(-50%);
      font-size:10px;opacity:.7;white-space:nowrap">${t.toLocaleString()}</div>`;
    html += `<div style="position:absolute;left:${left}%;top:14px;width:1px;height:8px;background:#667"></div>`;
  }
  // Two staggered rows keep short genes readable.
  SEGMENTS.forEach(([name, start, end], i) => {
    const mid = (start + end) / 2;
    const left = (mid / GENOME_LENGTH) * 100;
    const row = i % 2 === 0 ? 30 : 48;
    const segNt = end - start + 1;
    html += `<div style="position:absolute;left:${left}%;top:${row}px;transform:translateX(-50%);
      font-size:10px;white-space:nowrap;opacity:.92">${name}
      <span style="opacity:.6">${(segNt / CODON).toFixed(0)}aa</span></div>`;
  });
  html += `<div style="position:absolute;left:14px;bottom:2px;font-size:10px;opacity:.6">
    Overlaps kept: ORF1a/ORF1b (frameshift), ORF7a/ORF7b &middot; 1-based, inclusive</div>`;
  html += '</div>';
  footer.style.height = Math.max(BOTTOM_RESERVE, H - barBottom) + 'px';
  footer.innerHTML = html;
}

// ---- Render loop + resize --------------------------------------------
// No rotation any more; the loop is kept as part of the basic scaffold.
function animate() {
  requestAnimationFrame(animate);
  renderer.render(scene, camera);
}

function onResize() {
  W = window.innerWidth;
  H = window.innerHeight;
  camera.left = 0;
  camera.right = W;
  camera.top = H;
  camera.bottom = 0;
  camera.updateProjectionMatrix();
  renderer.setSize(W, H);
  drawAnnotations(buildBar());
}

window.addEventListener('resize', onResize);
drawAnnotations(buildBar());
animate();
