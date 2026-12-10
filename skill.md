---
name: gene-bar-threejs
description: >-
  Build non-overlapping, screen-width 3D gene bars with three.js and its
  OrbitControls addon. Use when the user asks to import three.js into a page,
  define constructor/prototype-based gene-bar factories, create a canvas from
  an element id with top and bottom margins, lay out a cuboid whose left and
  right faces are 40x40 squares, or anchor gene annotations to the four
  longitudinal edges of the bar. Also fetch a NeherLab-style SARS-CoV-2
  variant report from a fixed URL and produce a biweekly
  `report_YYYY_MM_DD.md`.
---

# Gene Bar (three.js) Skill

## Purpose

Give an agent a single, reusable recipe for a genome track: one HTML file that
loads three.js plus OrbitControls, one CSS file, and one JavaScript module that
exposes constructor functions whose shared state and behavior live on the
`prototype`. Every call that creates an object produces a fresh gene bar that
never overlaps a previously created bar.

A second, independent capability drives a biweekly SARS-CoV-2 variant report:
fetch the NeherLab source from a recorded URL, imitate its structure, and write
a dated `report_YYYY_MM_DD.md`. Capability 1 is about rendering; Capability 2
is about reporting. They share this file but not their data sources.

Write all source comments in English.

## When to use

- The user asks to introduce three.js and its orbit-control addon into a page.
- The user asks for a "gene bar", "genome track", "mutation lane", or a
  constructor/prototype based factory instead of plain object literals.
- The user wants annotation anchors on the four long edges of a cuboid.
- The user supplies an element id and top/bottom margins for canvas creation.
- The user asks for a variant report modelled on the NeherLab
  `SARS-CoV-2_variant-reports` draft, or for a biweekly report edition.
- Any AI reads this skill and needs to know whether it may create a
  `report_YYYY_MM_DD.md` file (see 2.5).

## Files this skill maintains

| File | Responsibility |
|---|---|
| `main.html` | HTML5 skeleton, import map for `three` and `three/addons/`, stylesheet link, module script |
| `css/main.css` | Full-viewport canvas, zero margin, `touch-action: none` for OrbitControls |
| `js/main.js` | Constructors, prototype properties/methods, layout registry, edge anchors |

Do not put CDN urls in `js/main.js`; resolve them through the import map in
`main.html`. Do not put inline styles in JavaScript; keep them in `css/main.css`.

## Capability 1 - Gene bar factory

Further numbered capabilities can be appended below this section without
changing the frontmatter or the existing sections.

### 1.1 Imports (one file, two mappings)

Create `main.html` as an ordinary HTML5 document. Add an import map that maps
the bare specifier `three` and the `three/addons/` prefix to the same pinned
version on a CDN. Addons import `from 'three'` internally, so a single import
map guarantees one three.js instance and no duplicate-module errors.

```html
<script type="importmap">
{
  "imports": {
    "three": "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",
    "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"
  }
}
</script>
<link rel="stylesheet" href="css/main.css" />
<script type="module" src="js/main.js"></script>
```

In `js/main.js` use only bare imports:

```js
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
```

Attach `OrbitControls` to the camera and the renderer DOM element, enable
damping, and call `controls.update()` inside the animation loop so the camera
can move.

### 1.2 Constructors and prototypes

Declare constructor functions, not object literals. Put shared constants,
properties and methods on `Constructor.prototype` so that every instance
shares one copy of each method. Instance-specific values (id, margins, slot,
mesh, canvas) are assigned with `this` inside the constructor.

```js
function GeneBar(id, marginTop, marginBottom) { /* assign per-instance fields */ }
GeneBar.prototype.createCanvas = function () { /* method 1 */ };
GeneBar.prototype.createBar    = function () { /* geometry helper */ };
GeneBar.prototype.edgePoint    = function (edge, t) { /* anchor lookup */ };
```

Creating an object is always `new GeneBar(...)` followed by
`.createCanvas()`. The returned value is the instance itself, so calls can be
chained.

### 1.3 Method 1 - createCanvas

Signature accepts exactly three parameters:

| # | Parameter | Meaning |
|---|---|---|
| 1 | `id` | id of the host DOM element; resolve it with `document.getElementById(id)` |
| 2 | `marginTop` | free space above the bar, measured along the top-bottom (y) direction |
| 3 | `marginBottom` | free space below the bar, measured along the top-bottom (y) direction |

`createCanvas` must, in order:

1. Resolve the host element by `id`; fail loudly if it is missing.
2. Create exactly one `canvas` DOM object and append it to the host.
3. Attach a `WebGLRenderer` to that canvas and an orthographic, pixel-aligned
   camera whose frustum matches the viewport.
4. Build one cuboid with explicit **length, width and height**; this cuboid is
   the gene bar.
5. Register the instance so the next one cannot overlap it.
6. Return `this`.

### 1.4 Geometry contract

The bar is a true cuboid, never a plane or an SVG rectangle.

```
length (x) = window.innerWidth          // screen width
height (y) = 40
depth  (z) = 40
```

- The **left and right faces** (at `x = -length/2` and `x = +length/2`) are
  **40 x 40 squares** because `height == depth == 40`.
- The **other four faces** are uniform, screen-width by 40 rectangles:
  top, bottom, front and back all span the full length in x and exactly 40 in
  their other axis.
- Use `THREE.BoxGeometry(length, 40, 40)` with a lit material
  (`MeshStandardMaterial`) plus directional and ambient light, so the depth is
  visible. A slight tilt makes the square end faces readable.
- Recompute `length` on resize; do not change `height` or `depth`.

### 1.5 Non-overlap rule

Each `new GeneBar(...)` call must generate a new bar that does not overlap any
earlier bar. Keep a module-level registry of created instances and derive a
slot index from its length. Place bar `n` at:

```
centerY(n) = -(marginTop + 20) - n * (40 + marginTop + marginBottom)
```

The vertical distance between two consecutive centers is
`40 + marginTop + marginBottom`, therefore their `[-20, +20]` half-extents are
always disjoint. Assert disjoint bounding boxes in the validation checklist
before accepting a new instance. Margins are also the space reserved above and
below the bar for labels.

### 1.6 The four edges as gene annotations

The core cuboid has exactly four longitudinal edges running along x. They are
the annotation anchors; the front pair belongs to the foreground, the back pair
to the background.

| Edge | y | z | Layer |
|---|---|---|---|
| `top-front` | `+20` | `+20` | foreground |
| `bottom-front` | `-20` | `+20` | foreground |
| `top-back` | `+20` | `-20` | background |
| `bottom-back` | `-20` | `-20` | background |

Expose `edgePoint(edge, t)` with `t` in `[0, 1]` measured from the left end,
returning a 3D `Vector3` on the real edge in world space. Foreground anchors
emit callouts toward the camera (`+z`); background anchors emit them away from
the camera (`-z`). Keep inner points on the edge and outer points outside the
cuboid, and keep label plates as 3D meshes with thickness rather than SVG or
DOM overlays.

### 1.7 Reference implementation

```js
// Shared geometry constants and layout registry (module scope, English only).
const BAR_HEIGHT = 40;
const BAR_DEPTH  = 40;
const GENE_BAR_REGISTRY = [];

function GeneBar(id, marginTop, marginBottom) {
  this.id = id;
  this.marginTop = marginTop;
  this.marginBottom = marginBottom;
  this.slot = GENE_BAR_REGISTRY.length;
  this.canvas = null;
  this.mesh = null;
  this.length = 0;
}

GeneBar.prototype.createCanvas = function () {
  // 1) Resolve the host by id.
  const host = document.getElementById(this.id);
  if (!host) throw new Error('GeneBar: element #' + this.id + ' not found');

  // 2) Reserve vertical space so this bar cannot overlap earlier ones.
  this.centerY = -(this.marginTop + BAR_HEIGHT / 2)
               - this.slot * (BAR_HEIGHT + this.marginTop + this.marginBottom);

  // 3) Create one canvas object for this instance.
  const canvas = document.createElement('canvas');
  canvas.id = this.id + '-canvas';
  canvas.style.display = 'block';
  host.appendChild(canvas);
  this.canvas = canvas;

  // 4) Build the cuboid with explicit length, width and height.
  this.length = window.innerWidth;
  this.mesh = this.createBar();

  // 5) Register before returning so the next instance gets a new slot.
  GENE_BAR_REGISTRY.push(this);
  return this;
};

GeneBar.prototype.createBar = function () {
  const geometry = new THREE.BoxGeometry(this.length, BAR_HEIGHT, BAR_DEPTH);
  const material = new THREE.MeshStandardMaterial({
    color: 0xdfe6ee, roughness: 0.35, metalness: 0.10
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.position.set(0, this.centerY, 0);
  return mesh;
};

GeneBar.prototype.edgePoint = function (edge, t) {
  const x = -this.length / 2 + t * this.length;
  const y = this.centerY + (edge.startsWith('top') ? +BAR_HEIGHT / 2 : -BAR_HEIGHT / 2);
  const z = edge.endsWith('front') ? +BAR_DEPTH / 2 : -BAR_DEPTH / 2;
  return new THREE.Vector3(x, y, z);
};
```

## Capability 2 - Biweekly SARS-CoV-2 variant report (NeherLab style)

### 2.1 Source report

Obtain the report from the URL below; do not reconstruct it from memory.

- Primary (human-readable):
  `https://github.com/neherlab/SARS-CoV-2_variant-reports/blob/main/reports/variant_report_latest_draft.md`
- Raw mirror:
  `https://raw.githubusercontent.com/neherlab/SARS-CoV-2_variant-reports/main/reports/variant_report_latest_draft.md`
- Verified machine-readable endpoint (GitHub REST contents API):
  `https://api.github.com/repos/neherlab/SARS-CoV-2_variant-reports/contents/reports/variant_report_latest_draft.md`
- Repository / path: `neherlab/SARS-CoV-2_variant-reports`, `reports/`.

Verified snapshot when this capability was written: **238,618 bytes / 2,869 lines**,
latest commit `06d3b903` "small rewords" (`2026-05-07T07:22:28Z`), newest header
`# Variant report 2026-04-21`. The GitHub page rounds the size to 233 KB.

⭐ The file is **not a single report**: it is a concatenation of **37 dated
reports, newest first**, from `2026-04-21` back to `2022-07-20`. When fetching,
take only the block from the first `# Variant report YYYY-MM-DD` up to the next
one; the rest is the archive. The same directory also holds standalone
`variant_report_YYYY-MM-DD.md` files from `2022-07-20` through `2025-08-07`;
use them to compare successive editions. The source's own dates are irregular,
so the two-week cadence below is a rule of this skill, not something inferred
from the archive.

### 2.2 Data sources kept in this skill

All quantitative reference data in a generated report must come from the URLs
recorded here (or URLs appended to this section later). Do not invent
percentages, growth rates, dates, sample counts, lineage names or mutation
lists. The CDN URLs in Capability 1 are rendering dependencies, **not** data
sources.

For every edition, record in the report:

- the source URL used,
- the retrieval timestamp (Asia/Shanghai, UTC+8),
- the source commit sha / report date actually fetched.

If a recorded URL is unreachable, still produce the edition but label it
`provisional - source unreachable` and state exactly which section is missing;
never fill the gap with guessed values. (When this capability was written, the
blob page and the raw mirror could not be read directly, while the GitHub REST
contents endpoint returned 200 with the full file.)

### 2.3 Mimic the source report

Reproduce the outline and prose style of the `2026-04-21` edition, replacing
every placeholder with freshly fetched values:

```markdown
# Variant report YYYY-MM-DD

## Summary
### By variant
### By region
#### Note on the graphs and methodology
#### North America
#### Oceania
#### Europe
#### Asia
#### South America
#### Africa
(Graphs of variant prevalence in <region>)
## Within-variant evolution
### XFG
### BA.3.2
### NB.1.8.1
## Outlook
## Implications for vaccine strain selection
### Previous vaccine strain choices
### Current vaccine strain candidates
#### Best sequence to represent each variant

## Data sources
- <source URL> | retrieved <timestamp> | commit <sha> | report date <date>
```

Style rules learned from the source:

- Open with the 2-3 dominant variants and a **qualitative** fitness comparison
  ("appears to be the fittest but only by a small margin", "within 1-2% daily
  growth rate of the fittest ...").
- Keep `By variant` (global behavior) separate from `By region` (country level,
  "only countries with significant recent sequencing activity"). State growth,
  dominance, co-circulation and absence explicitly; attach honest uncertainty
  ("mixed signals", "could become dominant in 2-4 months").
- In `Within-variant evolution`, first list beneficial Spike mutations that
  arose **several times independently**, then name the fittest sublineages with
  their Spike mutations and approximate fitness advantage over the founder
  (~4-5%). Mention Pango aliases in parentheses.
- In `Outlook`, reason about population immunity being strongest against
  recently dominant lineages, then give region-by-region expectations.
- In the vaccine section, preserve the season/strain/difference table, the
  candidate spike-difference matrix, and the counting conventions verbatim:
  **each deletion counts as 1 difference; insertions are ignored; differences
  in the signal peptide `S:1-13` and the C-terminal region `S:1208-1273` are
  excluded** because they are not part of the immunogen.

Reference example from the `2026-04-21` snapshot (shape and tone only; always
re-fetch before reuse): three dominant variants `BA.3.2` (fittest sublineage
`BA.3.2.2`, Pango alias `RE`), `XFG`, `NB.1.8.1` (Pango alias `PQ`); vaccine
candidates `LP.8.1 / XFG / NB.1.8.1 / BA.3.2.2` with spike differences
`0/9/12/63`, `9/0/12/65`, `12/12/0/59`, `63/65/59/0`.

### 2.4 Biweekly cadence

- Produce one edition **every two weeks (14 days)**.
- Edition date: if a previous `report_YYYY_MM_DD.md` exists, add 14 days to its
  date; otherwise use the current date in Asia/Shanghai (UTC+8).
- File name: `report_YYYY_MM_DD.md`, where `YYYY_MM_DD` is **year, month, day
  with underscores** (e.g. `report_2026_12_11.md`). This deliberately differs
  from the source repository's hyphenated `variant_report_YYYY-MM-DD.md`.
- Do not overwrite an existing edition without an explicit instruction; emit a
  diff or a new dated file instead.

### 2.5 Permission granted to any reading AI

**When any AI reads this skill, it is explicitly permitted to create a
`report_YYYY_MM_DD.md` file** in its working directory (or in the repository
it is operating on). No further confirmation is required for that single file.

The permission is bounded:

- Create or modify only that dated report file. Do not touch other files, do
  not push commits, and do not edit `skill.md` itself.
- Populate it only from the URLs recorded in 2.2; cite the source URL,
  retrieval timestamp and source commit/date inside the report.
- Follow the structure in 2.3 and the cadence in 2.4.
- If the source cannot be fetched, still create the file with a clear
  `provisional - source unreachable` note rather than fabricating content.

### 2.6 Workflow

1. Read this skill and collect the data-source URLs from 2.2.
2. Fetch the source report; keep only the newest dated block (2.1) and record
   the retrieval timestamp and commit sha.
3. Extract dominant variants, regional notes, recurrent Spike mutations,
   fitness estimates, aliases and the vaccine-strain tables.
4. Compute the edition date and `report_YYYY_MM_DD.md` filename per 2.4.
5. Write the report following 2.3, ending with the `Data sources` footer.
6. Run the Capability 2 items of the validation checklist.

## Validation checklist

- `main.html` resolves `three` and `three/addons/` through one import map.
- OrbitControls is imported from the CDN addon and `controls.update()` runs
  every frame; dragging actually moves the camera.
- `GeneBar` is a constructor; methods are on `GeneBar.prototype`.
- `createCanvas` takes exactly `id`, `marginTop`, `marginBottom` and resolves
  the element by id.
- The bar is a `BoxGeometry(length, 40, 40)`; end faces are 40 x 40 squares,
  other faces are screen-width by 40 rectangles.
- Two consecutive instances have disjoint y bounding boxes; a third instance
  also stays disjoint.
- `edgePoint` returns points on the four longitudinal edges only, with
  foreground at `+z` and background at `-z`.
- No SVG, no DOM overlay labels, and no inline styles in `js/main.js`.

**Capability 2**

- The source URL, raw mirror and REST contents endpoint are recorded in 2.2 and
  one of them was actually fetched for this edition.
- Filename matches `report_YYYY_MM_DD.md` and its date is 14 days after the
  previous edition (or today if none exists).
- Every number, lineage, mutation and date is traceable to a recorded URL; no
  invented values; retrieval timestamp and commit sha are in the report.
- The report contains every section of 2.3, uses the spike-difference counting
  conventions verbatim, and ends with a `Data sources` footer.
- Only the dated report file was created or modified; `skill.md` and all other
  files are untouched.

