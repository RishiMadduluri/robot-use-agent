// The recorded demo run, replayed in the browser. No physics here: only logged poses.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { toCreasedNormals } from 'three/addons/utils/BufferGeometryUtils.js';
import D from './data.json';
const raw = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer, root = document.getElementById('replay'), $ = q => root.querySelector(q);
function boot() {
  const box = $('.stage'), R = new THREE.WebGLRenderer({ antialias: true }); R.setPixelRatio(Math.min(devicePixelRatio, 2)); R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = .95; box.prepend(R.domElement);
  R.domElement.setAttribute('role', 'img'); R.domElement.setAttribute('aria-label', '3D replay of the arm building a brick tower');
  const S = new THREE.Scene(), bg = new THREE.Color(0xdfddd7); S.background = bg; S.fog = new THREE.Fog(bg, 1.3, 3.2); S.environment = new THREE.PMREMGenerator(R).fromScene(new RoomEnvironment(), .04).texture; S.environmentIntensity = .75; S.up.set(0, 0, 1);
  const cam = new THREE.PerspectiveCamera(30, 1, .02, 10); cam.up.set(0, 0, 1); cam.position.set(.80, -.24, .34); const C = new OrbitControls(cam, R.domElement); C.target.set(.17, .055, .085); C.enableDamping = true; C.enablePan = false; C.enableZoom = false; C.minPolarAngle = .5; C.maxPolarAngle = 1.5; C.update(); R.domElement.style.touchAction = 'pan-y';
  const key = new THREE.DirectionalLight(0xfff1df, 2.2); key.position.set(.9, .75, 1.3); key.target.position.set(.18, 0, 0); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 5; key.shadow.bias = -.0004; key.shadow.normalBias = .001; Object.assign(key.shadow.camera, { left: -.5, right: .5, top: .5, bottom: -.5, near: .2, far: 3 }); S.add(key, key.target);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(12, 12), new THREE.MeshStandardMaterial({ color: 0xd9d7d0, roughness: .9 })); floor.position.z = D.table; floor.receiveShadow = true; S.add(floor);
  const M = { arm: [0x1d1e21, .45, 0], servo: [0x0d0d0f, .3, 0], green: [0x0f9d4d, .25, .5], blue: [0x1b52cf, .25, .5], yellow: [0xf2b21b, .25, .5] }; for (const k in M) { const [c, r, l] = M[k]; M[k] = new THREE.MeshPhysicalMaterial({ color: c, roughness: r, clearcoat: l }); }
  const mesh = D.parts.map(p => { let g = new THREE.BufferGeometry(); const q = new Int16Array(raw(p.v)), v = new Float32Array(q.length); for (let i = 0; i < q.length; i++) v[i] = q[i] * p.scale; g.setAttribute('position', new THREE.BufferAttribute(v, 3)); g.setIndex(new THREE.BufferAttribute(new Uint16Array(raw(p.f)), 1)); g = toCreasedNormals(g, .5); const m = new THREE.Mesh(g, M[p.mat]); m.castShadow = m.receiveShadow = true; S.add(m); return m; });
  const P = new Int16Array(raw(D.pos)), Q = new Int16Array(raw(D.quat)), K = mesh.length, last = (D.n - 1) * D.step, ix = Object.fromEntries(D.parts.map((p, i) => [p.name, i]).filter(([n]) => ['green', 'blue', 'yellow'].includes(n)));
  const a = new THREE.Quaternion(), b = new THREE.Quaternion(), qa = (o, i, k) => { const j = (i * K + k) * 4; return o.set(Q[j + 1] / 32767, Q[j + 2] / 32767, Q[j + 3] / 32767, Q[j] / 32767).normalize(); };
  function pose(t) {
    const x = Math.min(t / D.step, D.n - 1), i = Math.floor(x), h = Math.min(i + 1, D.n - 1); let u = x - i, jump = false; for (let k = 0; k < K * 3; k++) if (Math.abs(P[i * K * 3 + k] - P[h * K * 3 + k]) > 900) jump = true; if (jump) u = 0;       // never blend across a rollback
    for (let k = 0; k < K; k++) { const p = (i * K + k) * 3, r = (h * K + k) * 3, g = n => (P[p + n] + (P[r + n] - P[p + n]) * u) / 20000; mesh[k].position.set(g(0), g(1), g(2)); mesh[k].quaternion.copy(qa(a, i, k)).slerp(qa(b, h, k), u); }
  }
  let t = 0, play = false, speed = 4, was = 0, turn = -1, seen = false, dirty = true; const range = $('input'), btn = $('.play'); range.max = last;
  const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
  D.marks.forEach(m => { const e = el('button', 'mark ' + (m.ok ? 'good' : 'bad'), m.label); e.style.left = 100 * m.t / last + '%'; e.onclick = () => { t = Math.max(0, m.t - 40); sync(); }; $('.marks').append(e); });
  function sync() {
    dirty = true; pose(t); range.value = t; $('.clock').textContent = (t / D.hz).toFixed(0) + ' s'; range.setAttribute('aria-valuetext', $('.clock').textContent);
    let n = D.turns.findIndex(w => t < w.end); if (n < 0) n = D.turns.length - 1; const w = D.turns[n];
    if (n !== turn) { turn = n; $('.turn').textContent = `Turn ${n + 1} of ${D.turns.length}`; $('.say').textContent = w.text; $('.code').textContent = w.code; $('.code').scrollTop = 0; }
    const E = $('.events'), done = w.events.filter(e => e.t <= t); if (E.childElementCount !== done.length || E.dataset.n != n) { E.dataset.n = n; E.replaceChildren(...done.map(e => { const d = el('li', e.kind === 'check' ? (e.ok ? 'ok' : 'no') : 'act'); d.append(el('b', '', e.kind === 'check' ? e.name : `${e.kind}("${e.name}")`)); if (e.detail) d.append(el('span', '', e.detail)); return d; })); E.scrollTop = 1e6; }
    const o = (p, q) => 1000 * Math.hypot(mesh[ix[p]].position.x - mesh[ix[q]].position.x, mesh[ix[p]].position.y - mesh[ix[q]].position.y); $('.live').textContent = `Sideways distance now: blue to green ${o('blue', 'green').toFixed(0)} mm, yellow to blue ${o('yellow', 'blue').toFixed(0)} mm`;
  }
  const set = p => { play = p; btn.textContent = p ? 'Pause' : 'Play'; }; btn.onclick = () => { if (t >= last) t = 0; set(!play); sync(); }; range.oninput = () => { set(false); t = +range.value; sync(); };
  root.querySelectorAll('.speed button').forEach(q => q.onclick = () => { speed = +q.dataset.s; root.querySelectorAll('.speed button').forEach(z => z.setAttribute('aria-pressed', z === q)); });
  const size = () => { const w = box.clientWidth, h = box.clientHeight; R.setSize(w, h, false); cam.aspect = w / h; cam.fov = w < h * 1.25 ? 38 : 30; cam.updateProjectionMatrix(); dirty = true; }; new ResizeObserver(size).observe(box); size();
  new IntersectionObserver(e => { seen = e[0].isIntersecting; was = 0; }, { threshold: .05 }).observe(box);
  C.addEventListener('change', () => dirty = true);
  R.setAnimationLoop(now => { if (!seen) return; const dt = was ? Math.min(now - was, 100) / 1000 : 0; was = now; if (play) { t += dt * D.hz * speed; if (t >= last) { t = last; set(false); } sync(); } C.update(); if (dirty) { R.render(S, cam); dirty = false; } });
  sync(); window.replayAt = x => { set(false); t = x; sync(); R.render(S, cam); };
}
try { boot(); } catch (e) { console.error(e); $('.stage').textContent = 'This browser cannot show the 3D replay. The video above shows the same run.'; }
