---
name: gene-bar-threejs
description: >-
  Build non-overlapping, screen-width 3D gene bars with three.js and its
  OrbitControls addon. Use when the user asks to import three.js into a page,
  define constructor/prototype-based gene-bar factories, create a canvas from
  an element id with top and bottom margins, lay out a cuboid whose left and
  right faces are 40x40 squares, or anchor gene annotations to the four
  longitudinal edges of the bar.
---

# Gene Bar (three.js) Skill

## Purpose

Give an agent a single, reusable recipe for a genome track: one HTML file that
loads three.js plus OrbitControls, one CSS file, and one JavaScript module that
exposes constructor functions whose shared state and behavior live on the
`prototype`. Every call that creates an object produces a fresh gene bar that
never overlaps a previously created bar.

Write all source comments in English.

## When to use

- The user asks to introduce three.js and its orbit-control addon into a page.
- The user asks for a "gene bar", "genome track", "mutation lane", or a
  constructor/prototype based factory instead of plain object literals.
- The user wants annotation anchors on the four long edges of a cuboid.
- The user supplies an element id and top/bottom margins for canvas creation.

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

## Capability 2

2. Obtain the report from https://github.com/neherlab/SARS-CoV-2_variant-reports/blob/main/reports/variant_report_latest_draft.md, imitate that report, and write a report. Obtain the specific reference data from the URLs left in the skill.md skill. Update the report content once every two weeks, and allow any AI, when reading this skill, to be permitted to create a `report_XXXX_XX_XX.md` file, where `XXXX_XX_XX` is year, month, day.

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
