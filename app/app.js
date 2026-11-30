// Eidolon's page: the picture and the settings on the left, the model in a three.js viewer in the middle.
// The work happens in eidolon.py (/api/make, /api/export, /api/status).
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/OrbitControls.js';
import { GLTFLoader } from 'three/addons/GLTFLoader.js';

const $ = id => document.getElementById(id);
let picture = null;      // the chosen picture, as a data URL
let modelId = null;      // the server's id for the last model (for saving)
let model = null;        // its three.js object
let busy = false;

// ---- the viewer -------------------------------------------------------------------------------------------------
const canvas = $('canvas');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(2, window.devicePixelRatio));
renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x1a1a1a);
const camera = new THREE.PerspectiveCamera(35, 1, 0.01, 100);
camera.position.set(1.6, 1.0, 2.2);
const controls = new OrbitControls(camera, canvas);
controls.target.set(0, 0.45, 0);
controls.enableDamping = true;
controls.autoRotateSpeed = 1.2;
scene.add(new THREE.HemisphereLight(0xffffff, 0x404040, 2.2));
const sun = new THREE.DirectionalLight(0xffffff, 1.6);
sun.position.set(2, 3, 2);
scene.add(sun);
const grid = new THREE.GridHelper(4, 20, 0x3a3a3a, 0x2a2a2a);
scene.add(grid);
const clay = new THREE.MeshStandardMaterial({ color: 0xbdbdbd, roughness: 0.85 });
const originals = new Map();

function resize() {
  const r = $('view').getBoundingClientRect();
  renderer.setSize(r.width, r.height - 32, false);
  canvas.style.height = (r.height - 32) + 'px';
  camera.aspect = r.width / Math.max(1, r.height - 32);
  camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe($('view'));
(function loop() {
  controls.autoRotate = $('spin').checked && !!model;
  controls.update();
  renderer.render(scene, camera);
  requestAnimationFrame(loop);
})();

function styleModel() {
  if (!model) return;
  model.traverse(o => {
    if (!o.isMesh) return;
    if (!originals.has(o)) originals.set(o, o.material);
    const m = $('clay').checked ? clay : originals.get(o);
    m.wireframe = $('wire').checked;
    o.material = m;
  });
}
['wire', 'clay'].forEach(id => $(id).addEventListener('change', styleModel));

function showModel(glbBase64) {
  const bytes = Uint8Array.from(atob(glbBase64), c => c.charCodeAt(0));
  new GLTFLoader().parse(bytes.buffer, '', gltf => {
    if (model) scene.remove(model);
    originals.clear();
    model = gltf.scene;
    // standing on the grid, the camera framing it
    const box = new THREE.Box3().setFromObject(model);
    const size = box.getSize(new THREE.Vector3()), centre = box.getCenter(new THREE.Vector3());
    model.position.sub(new THREE.Vector3(centre.x, box.min.y, centre.z));
    scene.add(model);
    const h = Math.max(size.x, size.y, size.z);
    controls.target.set(0, size.y / 2, 0);
    camera.position.set(h * 0.6, size.y * 0.75, h * 2.2);   // in front, a little to the side
    styleModel();
    $('empty').hidden = true;
  }, err => status('Couldn\'t show the model: ' + err));
}

// ---- the picture --------------------------------------------------------------------------------------------------
function choose(file) {
  if (!file || !file.type.startsWith('image/')) return;
  const r = new FileReader();
  r.onload = () => {
    picture = r.result;
    $('picture').src = picture; $('picture').hidden = false; $('dropText').hidden = true;
    $('cutRow').hidden = true;
    $('name').value = file.name.replace(/\.[^.]+$/, '') || 'eidolon';
    refresh();
  };
  r.readAsDataURL(file);
}
$('file').addEventListener('change', e => choose(e.target.files[0]));
$('drop').addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') $('file').click(); });
['dragenter', 'dragover'].forEach(t => document.addEventListener(t, e => { e.preventDefault(); $('drop').classList.add('over'); }));
['dragleave', 'drop'].forEach(t => document.addEventListener(t, e => { e.preventDefault(); $('drop').classList.remove('over'); }));
document.addEventListener('drop', e => choose(e.dataTransfer.files[0]));
document.addEventListener('paste', e => { const f = [...e.clipboardData.files][0]; if (f) choose(f); });

// ---- the settings ---------------------------------------------------------------------------------------------------
const outputs = {
  foreground: v => Math.round(v * 100) + '%',
  resolution: v => v + (v >= 320 ? ' (slow)' : ''),
  threshold: v => v,
  smooth: v => v == 0 ? 'off' : v,
  height: v => v == 0 ? 'as made' : v + ' cm',
};
for (const id in outputs) {
  const show = () => { $(id + 'Out').textContent = outputs[id]($(id).value); localStorage.setItem('eidolon.' + id, $(id).value); };
  const saved = localStorage.getItem('eidolon.' + id);
  if (saved !== null) $(id).value = saved;
  $(id).addEventListener('input', show);
  show();
}

function settings() {
  return { removeBg: $('removeBg').checked, foreground: +$('foreground').value, resolution: +$('resolution').value,
           threshold: +$('threshold').value, smooth: +$('smooth').value, colours: $('colours').checked,
           largest: $('largest').checked };
}

// ---- making and saving ------------------------------------------------------------------------------------------------
function status(s) { $('status').textContent = s; }
function refresh() {
  $('make').disabled = !picture || busy;
  $('save').disabled = !modelId || busy;
  $('busy').hidden = !busy;
}

async function make() {
  if (!picture || busy) return;
  busy = true; refresh(); status('Making the model...'); $('stats').textContent = '';
  try {
    const r = await fetch('api/make', { method: 'POST', headers: { 'Content-Type': 'application/json' },
                                        body: JSON.stringify({ image: picture, settings: settings() }) });
    const j = await r.json();
    if (!r.ok) throw new Error(j.error || r.statusText);
    modelId = j.id;
    $('cutout').src = j.cutout; $('cutRow').hidden = false;
    showModel(j.glb);
    status(`Made in ${j.stats.seconds} s on ${j.stats.device}`);
    $('stats').textContent = `${j.stats.faces.toLocaleString()} triangles, ${j.stats.vertices.toLocaleString()} points`;
  } catch (e) {
    status('Couldn\'t make it: ' + e.message);
  }
  busy = false; refresh();
}
$('make').addEventListener('click', make);

$('save').addEventListener('click', () => {
  if (!modelId) return;
  const q = new URLSearchParams({ id: modelId, fmt: $('fmt').value, height: $('height').value, name: $('name').value });
  const a = document.createElement('a');
  a.href = 'api/export?' + q; a.download = `${$('name').value || 'eidolon'}.${$('fmt').value}`;
  document.body.appendChild(a); a.click(); a.remove();
});

document.addEventListener('keydown', e => {
  if (e.ctrlKey && e.key.toLowerCase() === 'o') { e.preventDefault(); $('file').click(); }
  if (e.key === 'Enter' && document.activeElement.tagName !== 'INPUT') make();
  if (e.ctrlKey && e.key.toLowerCase() === 's') { e.preventDefault(); $('save').click(); }
});

// ---- the panel's width (drag the line; remembered) ---------------------------------------------------------------------
const panel = $('panel'), handle = $('handle');
const savedW = localStorage.getItem('eidolon.panel');
if (savedW) document.documentElement.style.setProperty('--panel-w', savedW + 'px');
handle.addEventListener('pointerdown', e => {
  handle.setPointerCapture(e.pointerId); handle.classList.add('drag');
  const move = ev => {
    const w = Math.max(260, Math.min(620, ev.clientX));
    document.documentElement.style.setProperty('--panel-w', w + 'px');
    localStorage.setItem('eidolon.panel', w);
  };
  handle.addEventListener('pointermove', move);
  handle.addEventListener('pointerup', () => { handle.removeEventListener('pointermove', move); handle.classList.remove('drag'); }, { once: true });
});

// ---- the server's state ---------------------------------------------------------------------------------------------
async function poll() {
  try {
    const s = await (await fetch('api/status')).json();
    if (busy || !s.ready) status(s.stage);
    else if (!modelId) status(s.stage);
  } catch (e) {
    status('Eidolon isn\'t running: start it with run.bat');
  }
  setTimeout(poll, busy ? 700 : 2500);
}
poll();
refresh();
