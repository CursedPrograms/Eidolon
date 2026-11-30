// Eidolon GitHub Pages: feature cards and the footer year.
(function () {
  'use strict';
  const features = [
  [
    "One picture in",
    "A photo, a render or a drawing of one character or thing; the background comes off by itself."
  ],
  [
    "A 3D model out",
    "About 5 seconds on an RTX 2060, with its colours, watertight, facing the front."
  ],
  [
    "Every setting a slider",
    "Object size, detail, threshold and smoothing; stray bits dropped."
  ],
  [
    "Save it anywhere",
    "GLB, OBJ, STL or PLY, standing on the ground at a real height."
  ],
  [
    "On your own PC",
    "TripoSR (MIT) on your graphics card, through a local page."
  ]
];
  const grid = document.getElementById('features');
  if (grid) {
    for (const [title, text] of features) {
      const card = document.createElement('article');
      const h = document.createElement('h2'); h.textContent = title;
      const p = document.createElement('p'); p.textContent = text;
      card.append(h, p); grid.appendChild(card);
    }
  }
  const year = document.getElementById('year');
  if (year) year.textContent = String(Math.max(2026, new Date().getFullYear()));
})();
