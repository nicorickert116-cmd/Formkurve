/* Formkurve · Avatar-Labor
   Testseite für einen realistischen 3D-Avatar (nicht Teil der App).
   three.js r187 liegt lokal in ./vendor, das Modell in ./assets (Quellen und Lizenzen: LIZENZEN.md). */
import * as THREE from 'three';
import { GLTFLoader, MeshoptDecoder, OrbitControls, EffectComposer, RenderPass, UnrealBloomPass, OutputPass } from 'three/addons';

/* ---------- Muskelgruppen wie in der App (GROUPS in src/app/02_library.js), Reihenfolge = Attribute im Modell ---------- */
const GROUPS = ['Brust', 'Rücken', 'Schultern', 'Bizeps', 'Trizeps', 'Beine', 'Po & Beinbeuger', 'Waden', 'Rumpf'];
const gLabel = g => (g === 'Rumpf' ? 'Bauch' : g);
const EXERCISES = {
  bench: { name: 'Bankdrücken', w: { Brust: 1, Trizeps: 0.55, Schultern: 0.5 } },
  squat: { name: 'Kniebeugen', w: { Beine: 1, 'Po & Beinbeuger': 0.65, Rumpf: 0.3, 'Rücken': 0.25, Waden: 0.2 } },
  pullup: { name: 'Klimmzüge', w: { 'Rücken': 1, Bizeps: 0.6, Schultern: 0.3, Rumpf: 0.2 } },
};
const DEF = { muscle: 60, fat: 22, group: 50 };
const ASSET_V = '1';

/* ---------- Renderer, Szene, Kamera ---------- */
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
let pixelRatio = Math.min(window.devicePixelRatio || 1, 2);
renderer.setPixelRatio(pixelRatio);
renderer.setSize(innerWidth, innerHeight, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(30, innerWidth / innerHeight, 0.05, 60);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.enablePan = false;
controls.rotateSpeed = 0.9;
controls.minDistance = 1.1;
controls.maxDistance = 7;
controls.minPolarAngle = 0.25;
controls.maxPolarAngle = Math.PI * 0.56;

/* Hintergrund: fast schwarz, leichter Lichtschein hinter der Figur */
function makeBackground() {
  const c = document.createElement('canvas'); c.width = 64; c.height = 256;
  const x = c.getContext('2d');
  const g = x.createLinearGradient(0, 0, 0, 256);
  g.addColorStop(0, '#030506'); g.addColorStop(0.55, '#081011'); g.addColorStop(0.8, '#0a1514'); g.addColorStop(1, '#050808');
  x.fillStyle = g; x.fillRect(0, 0, 64, 256);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
scene.background = makeBackground();

/* Umgebung für Reflexionen: dunkles Studio mit Softboxen (warm vorne, türkis hinten) */
function makeEnvironment() {
  const env = new THREE.Scene();
  env.add(new THREE.Mesh(new THREE.BoxGeometry(20, 20, 20), new THREE.MeshBasicMaterial({ color: 0x050707, side: THREE.BackSide })));
  const panel = (w, h, color, k, pos, look) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(k), side: THREE.DoubleSide }));
    m.position.set(...pos); m.lookAt(...look); env.add(m);
  };
  panel(4, 5, 0xfff0e2, 3.2, [-4.5, 4, 6], [0, 1, 0]);     // Key-Softbox
  panel(3, 3, 0xdde8ff, 0.8, [5, 2, 5], [0, 1, 0]);        // Fill
  panel(6, 3, 0xffffff, 0.9, [0, 9, 0], [0, 0, 0]);        // oben
  panel(1.2, 7, 0x2fe3d3, 4.0, [-6, 3, -5], [0, 1, 0]);    // Randlicht links
  panel(1.2, 7, 0x2fe3d3, 3.2, [6, 3, -5], [0, 1, 0]);     // Randlicht rechts
  const pm = new THREE.PMREMGenerator(renderer);
  const rt = pm.fromScene(env, 0.035);
  pm.dispose();
  return rt.texture;
}
scene.environment = makeEnvironment();
scene.environmentIntensity = 0.38;

/* ---------- Licht-Rig: dreht mit der Kamera, damit Key- und Randlicht von jeder Seite passen ---------- */
const rig = new THREE.Group(); scene.add(rig);
const key = new THREE.DirectionalLight(0xfff0e4, 3.1);
key.position.set(-1.6, 3.2, 2.6);
key.castShadow = true;
key.shadow.mapSize.set(1024, 1024);
key.shadow.camera.left = -1.6; key.shadow.camera.right = 1.6; key.shadow.camera.top = 2.2; key.shadow.camera.bottom = -1.2;
key.shadow.camera.near = 0.5; key.shadow.camera.far = 9;
key.shadow.bias = -0.0004; key.shadow.normalBias = 0.025; key.shadow.radius = 5;
const keyTarget = new THREE.Object3D(); keyTarget.position.set(0, 0.9, 0); scene.add(keyTarget); key.target = keyTarget;
const fill = new THREE.DirectionalLight(0xd8e4ff, 0.22); fill.position.set(2.4, 1.4, 2.2);
const rimL = new THREE.DirectionalLight(0x35e6d6, 5.2); rimL.position.set(-2.6, 1.9, -2.4);
const rimR = new THREE.DirectionalLight(0x35e6d6, 4.2); rimR.position.set(2.7, 1.5, -2.2);
const top = new THREE.DirectionalLight(0xffffff, 0.4); top.position.set(0.2, 4, 0.4);
[key, fill, rimL, rimR, top].forEach(l => rig.add(l));
[fill, rimL, rimR, top].forEach(l => { l.target = keyTarget; });
scene.add(new THREE.HemisphereLight(0x1c3a38, 0x020303, 0.25));

/* ---------- Boden: dunkel, leicht glänzend, leuchtender türkiser Ring ---------- */
function makeFloorTexture() {
  const S = 512, c = document.createElement('canvas'); c.width = c.height = S;
  const x = c.getContext('2d'), m = S / 2;
  x.fillStyle = '#000'; x.fillRect(0, 0, S, S);
  const g = x.createRadialGradient(m, m, 0, m, m, m * 0.3);
  g.addColorStop(0, 'rgba(30,130,120,0.5)'); g.addColorStop(0.6, 'rgba(22,100,92,0.22)'); g.addColorStop(1, 'rgba(0,0,0,0)');
  x.fillStyle = g; x.fillRect(0, 0, S, S);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const floor = new THREE.Mesh(new THREE.CircleGeometry(9, 96), new THREE.MeshStandardMaterial({
  color: 0x0b0e0f, roughness: 0.4, metalness: 0.0, emissive: 0xffffff, emissiveMap: makeFloorTexture(), emissiveIntensity: 1.0, envMapIntensity: 0.3,
}));
floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
// Ring als eigenes Netz: scharf in jeder Entfernung, hell genug für den Bloom
const RING_R = 0.5;
const ring = new THREE.Mesh(new THREE.RingGeometry(RING_R - 0.12, RING_R + 0.12, 160, 1), new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false,
  uniforms: { r0: { value: RING_R } },
  vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `uniform float r0; varying vec2 vP;
void main(){
  float d = length(vP) - r0;
  float core = exp(-pow(d / 0.0045, 2.0)), halo = exp(-pow(d / 0.03, 2.0)), wide = exp(-pow(d / 0.09, 2.0));
  vec3 c = vec3(0.22, 1.0, 0.92);
  gl_FragColor = vec4(c * (core * 2.2 + halo * 0.4 + wide * 0.08), 1.0);
}`,
}));
ring.rotation.x = -Math.PI / 2; ring.position.y = 0.003; ring.renderOrder = 2; scene.add(ring);
// Abdunkeln zum Rand, damit der Boden im Schwarz verschwindet
const fade = new THREE.Mesh(new THREE.RingGeometry(0.9, 9.1, 96), new THREE.ShaderMaterial({
  transparent: true, depthWrite: false,
  uniforms: { c: { value: new THREE.Color(0x070d0d) } },
  vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: 'uniform vec3 c; varying vec2 vP; void main(){ float r = length(vP); gl_FragColor = vec4(c, smoothstep(1.0, 3.0, r)); }',
}));
fade.rotation.x = -Math.PI / 2; fade.position.y = 0.002; scene.add(fade);

/* ---------- Bloom (Ring + Muskelleuchten) ---------- */
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 }));
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.5, 0.55, 0.92);
composer.addPass(bloom);
composer.addPass(new OutputPass());
function resize() {
  const w = innerWidth, h = innerHeight;
  camera.aspect = w / h;
  if (camera.view) camera.setViewOffset(w, h, camera.view.offsetX, camera.view.offsetY, w, h); else camera.updateProjectionMatrix();
  renderer.setPixelRatio(pixelRatio); renderer.setSize(w, h, false);
  composer.setPixelRatio(pixelRatio); composer.setSize(w, h);
  bloom.setSize(Math.round(w * pixelRatio / 2), Math.round(h * pixelRatio / 2));
}
addEventListener('resize', resize);

/* ---------- Haut-Material: PBR + weiches Streulicht (Wrap) + Leuchten von innen ---------- */
const U = {
  uGlowA: { value: new THREE.Vector4() }, uGlowB: { value: new THREE.Vector4() }, uGlowC: { value: new THREE.Vector4() },
  uSelA: { value: new THREE.Vector4() }, uSelB: { value: new THREE.Vector4() }, uSelC: { value: new THREE.Vector4() },
  uGlowColor: { value: new THREE.Color(1.0, 0.045, 0.022) }, uSelColor: { value: new THREE.Color(0.2, 0.95, 0.85) },
  uTime: { value: 0 }, uGlowK: { value: 0 }, uSelK: { value: 0 },
};
function patchSkin(mat) {
  mat.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, U);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
attribute vec4 groupsA; attribute vec4 groupsB; attribute vec4 groupsC;
uniform vec4 uGlowA, uGlowB, uGlowC, uSelA, uSelB, uSelC;
varying float vGlow; varying float vSel; varying float vShorts;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vGlow = dot(groupsA, uGlowA) + dot(groupsB, uGlowB) + dot(groupsC, uGlowC);
vSel = dot(groupsA, uSelA) + dot(groupsB, uSelB) + dot(groupsC, uSelC);
vShorts = groupsC.y;`);
    const phys = THREE.ShaderChunk.lights_physical_pars_fragment
      .replace('void RE_Direct_Physical(', 'float gSkin = 1.0;\nvoid RE_Direct_Physical(')
      .replace('reflectedLight.directDiffuse += irradiance * diffuseBRDF * ( 1.0 - F );', `{
		// Hautstreuung: rot gewichtetes Wrap-Lighting nur für den diffusen Anteil
		vec3 wrapW = vec3( 0.36, 0.15, 0.1 ) * gSkin;
		float ndl = dot( geometryNormal, directLight.direction );
		vec3 irrW = clamp( ( vec3( ndl ) + wrapW ) / ( 1.0 + wrapW ), 0.0, 1.0 ) * directLight.color;
		reflectedLight.directDiffuse += irrW * diffuseBRDF * ( 1.0 - F );
	}`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform vec4 uGlowA, uGlowB, uGlowC, uSelA, uSelB, uSelC;
uniform vec3 uGlowColor, uSelColor; uniform float uTime, uGlowK, uSelK;
varying float vGlow; varying float vSel; varying float vShorts;`)
      .replace('#include <lights_physical_pars_fragment>', phys)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
gSkin = 1.0 - vShorts;
{
  vec3 nTex = vec3(0.0, 0.0, 1.0);
  #ifdef USE_NORMALMAP
    nTex = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
  #endif
  float groove = clamp( 1.0 - ( 1.0 - nTex.z ) * 7.0, 0.0, 1.0 );   // Muskeltrennungen dunkler
  float facing = clamp( dot( normal, normalize( vViewPosition ) ), 0.0, 1.0 );
  float g = pow( clamp( vGlow, 0.0, 1.4 ), 1.35 ) * uGlowK * ( 1.0 - 0.7 * vShorts );
  float pulse = 0.85 + 0.15 * sin( uTime * 2.4 );
  // Leuchten „von innen“: in der Muskelmitte und frontal am stärksten, in Furchen schwächer
  float inner = pow( facing, 1.5 ) * mix( 0.3, 1.0, groove );
  diffuseColor.rgb = mix( diffuseColor.rgb, diffuseColor.rgb * vec3( 1.0, 0.3, 0.24 ), clamp( g, 0.0, 1.0 ) * 0.55 );
  totalEmissiveRadiance += uGlowColor * g * pulse * ( 0.12 + 0.75 * inner );
  float s = clamp( vSel, 0.0, 1.0 ) * uSelK;
  totalEmissiveRadiance += uSelColor * s * ( 0.2 + 0.08 * sin( uTime * 4.0 ) ) * mix( 0.5, 1.0, groove );
}`);
  };
  mat.customProgramCacheKey = () => 'fk-skin-1';
}

/* ---------- Laden ---------- */
const loadTxt = document.getElementById('loadTxt');
const texLoader = new THREE.TextureLoader();
const loadTex = (url, srgb) => new Promise(res => texLoader.load(url, t => {
  t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.anisotropy = Math.min(4, renderer.capabilities.getMaxAnisotropy()); res(t);
}, undefined, () => res(null)));
const gltfLoader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);

let avatar = null, body = null, bones = {}, restQ = {}, restP = {};
const state = { muscle: DEF.muscle, fat: DEF.fat, groups: Object.fromEntries(GROUPS.map(g => [g, DEF.group])), ex: '', sel: null, pose: 'stand' };

async function load() {
  const [gltf, albedo, normal, orm] = await Promise.all([
    gltfLoader.loadAsync(`assets/avatar.glb?v=${ASSET_V}`, e => { if (e.total) loadTxt.textContent = `Avatar wird geladen … ${Math.round(e.loaded / e.total * 100)} %`; }),
    loadTex(`assets/skin_albedo.jpg?v=${ASSET_V}`, true), loadTex(`assets/skin_normal.png?v=${ASSET_V}`, false), loadTex(`assets/skin_orm.jpg?v=${ASSET_V}`, false),
  ]);
  avatar = gltf.scene;
  avatar.traverse(o => { if (o.isSkinnedMesh) body = o; if (o.isBone) bones[o.name] = o; });
  const geo = body.geometry;
  geo.setAttribute('groupsA', geo.getAttribute('_groups_a'));
  geo.setAttribute('groupsB', geo.getAttribute('_groups_b'));
  geo.setAttribute('groupsC', geo.getAttribute('_groups_c'));
  const mat = new THREE.MeshPhysicalMaterial({
    color: 0xffffff, map: albedo, normalMap: normal, roughnessMap: orm, aoMap: orm, aoMapIntensity: 1.0,
    roughness: 1.0, metalness: 0.0, specularIntensity: 0.55, specularColor: new THREE.Color(1, 0.97, 0.95),
    sheen: 0.25, sheenRoughness: 0.55, sheenColor: new THREE.Color(0.85, 0.48, 0.38), envMapIntensity: 0.9,
  });
  if (!albedo) mat.color.set(0xc99a7e);
  if (!orm) mat.roughness = 0.5;
  mat.normalScale.set(1, 1);
  patchSkin(mat);
  body.material = mat;
  body.castShadow = true; body.receiveShadow = true;
  body.frustumCulled = false;
  for (const b of Object.values(bones)) { restQ[b.name] = b.quaternion.clone(); restP[b.name] = b.position.clone(); }
  scene.add(avatar);
  buildBench();
  applyPose('stand', true);
  applyBody();
  setView('front', true);
  document.getElementById('load').classList.add('done');
  window.__lab = { THREE, camera, controls, scene, state, body, bones, setView, applyBody, applyGlow, applyPose, select, setEx, U };
  window.__avatarReady = true;
}

/* ---------- Körperregler → Morph-Targets ---------- */
function morph(name, v) { const i = body.morphTargetDictionary[name]; if (i !== undefined) body.morphTargetInfluences[i] = v; }
function applyBody() {
  if (!body) return;
  const m = state.muscle / 100, f = state.fat / 100;
  const m0 = DEF.muscle / 100, f0 = DEF.fat / 100;
  morph('muscle', m > m0 ? (m - m0) / (1 - m0) : 0);
  morph('untrained', m < m0 ? (m0 - m) / m0 : 0);
  morph('fat', f > f0 ? (f - f0) / (1 - f0) : 0);
  morph('lean', f < f0 ? (f0 - f) / f0 * 0.8 : 0);
  // Definition: bei wenig Fett klar sichtbar, bei viel Fett weich
  const dk = (mm, ff) => THREE.MathUtils.clamp(1.25 - ff * 1.6, 0.03, 1.15) * (0.45 + 0.65 * mm);
  const def = Math.min(1.4, dk(m, f) / dk(m0, f0));   // 1 = Standard (Texturen sind darauf abgestimmt)
  morph('definition', def);
  body.material.normalScale.setScalar(0.1 + 0.9 * def);
  for (const g of GROUPS) morph(g, (state.groups[g] - 50) / 50 * (g === 'Rumpf' ? 1.0 : 1.0));
}
function applyGlow() {
  const v = new Array(12).fill(0);
  const ex = EXERCISES[state.ex];
  if (ex) for (const [g, w] of Object.entries(ex.w)) v[GROUPS.indexOf(g)] = w;
  U.uGlowA.value.set(v[0], v[1], v[2], v[3]); U.uGlowB.value.set(v[4], v[5], v[6], v[7]); U.uGlowC.value.set(v[8], 0, 0, 0);
  const s = new Array(12).fill(0);
  if (state.sel) s[GROUPS.indexOf(state.sel)] = 1;
  U.uSelA.value.set(s[0], s[1], s[2], s[3]); U.uSelB.value.set(s[4], s[5], s[6], s[7]); U.uSelC.value.set(s[8], 0, 0, 0);
}

/* ---------- Posen über das Skelett ---------- */
const _v1 = new THREE.Vector3(), _v2 = new THREE.Vector3(), _q1 = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _q3 = new THREE.Quaternion();
function wpos(name, out = new THREE.Vector3()) { return bones[name].getWorldPosition(out); }
function aim(name, childName, dir) {
  const b = bones[name];
  b.updateWorldMatrix(true, true);
  const cur = wpos(childName, _v2).sub(wpos(name, _v1)).normalize();
  const q = _q1.setFromUnitVectors(cur, _v1.copy(dir).normalize());
  const wq = b.getWorldQuaternion(_q2);
  const pq = b.parent.getWorldQuaternion(_q3).invert();
  b.quaternion.copy(pq.multiply(q.multiply(wq)));
  b.updateWorldMatrix(false, true);
}
function twist(name, angle) {
  const b = bones[name];
  const child = b.children.find(c => c.isBone);
  if (!child) return;
  b.quaternion.multiply(_q1.setFromAxisAngle(_v1.copy(child.position).normalize(), angle));
  b.updateWorldMatrix(false, true);
}
function rotW(name, axis, angle) {
  const b = bones[name];
  const q = _q1.setFromAxisAngle(axis, angle);
  const wq = b.getWorldQuaternion(_q2);
  const pq = b.parent.getWorldQuaternion(_q3).invert();
  b.quaternion.copy(pq.multiply(q.multiply(wq)));
  b.updateWorldMatrix(false, true);
}
/* Finger beugen: k = 0 locker, 1 Faust (Griff um die Hantelstange) */
const FINGERS = [['index', 0.85], ['middle', 1], ['ring', 1.1], ['pinky', 1.25]];
function curl(L, s, k) {
  const fd = wpos('middle_02' + L, new THREE.Vector3()).sub(wpos('middle_01' + L, new THREE.Vector3())).normalize();
  const ax = wpos('index_01' + L, new THREE.Vector3()).sub(wpos('pinky_01' + L, new THREE.Vector3()));
  ax.sub(fd.clone().multiplyScalar(ax.dot(fd))).normalize();
  const A = [0.26 + 1.3 * k, 0.4 + 1.25 * k, 0.28 + 0.8 * k];
  for (const [f, m] of FINGERS) for (let i = 0; i < 3; i++) rotW(`${f}_0${i + 1}${L}`, ax, CURL_SIGN * s * A[i] * Math.min(m, 1 + 0.25 * (1 - k)));
  for (let i = 0; i < 3; i++) rotW(`thumb_0${i + 1}${L}`, ax, CURL_SIGN * s * (0.1 + 0.35 * k));
}
const CURL_SIGN = 1;
function palmNormal(L, s) {
  const fd = wpos('middle_02' + L, new THREE.Vector3()).sub(wpos('middle_01' + L, new THREE.Vector3())).normalize();
  const ax = wpos('index_01' + L, new THREE.Vector3()).sub(wpos('pinky_01' + L, new THREE.Vector3()));
  ax.sub(fd.clone().multiplyScalar(ax.dot(fd))).normalize();
  return ax.cross(fd).multiplyScalar(s * CURL_SIGN);
}
function resetBones() {
  for (const n in bones) { bones[n].quaternion.copy(restQ[n]); bones[n].position.copy(restP[n]); }
  avatar.updateMatrixWorld(true);
}
const D = (x, y, z) => new THREE.Vector3(x, y, z);
function standPose() {
  resetBones();
  for (const s of [1, -1]) {
    const L = s > 0 ? '_l' : '_r';
    aim('upperarm' + L, 'lowerarm' + L, D(0.4 * s, -1, 0.02));
    aim('lowerarm' + L, 'hand' + L, D(0.2 * s, -1, 0.17));
    twist('lowerarm' + L, -0.55 * s);
    aim('hand' + L, 'middle_01' + L, D(0.12 * s, -1, 0.1));
    curl(L, s, 0);
  }
}
/* Bankdrücken: liegend auf der Bank, Langhantel per 2-Gelenk-IK in den Händen */
const BENCH = { padTop: 0.47, barTopY: 0, barBottomY: 0, barZ: 0, grip: 0.43 };
function benchPose(t) {
  resetBones();
  const root = bones.Root;
  root.quaternion.setFromAxisAngle(D(1, 0, 0), -Math.PI / 2);
  root.updateWorldMatrix(true, true);
  // Rumpf liegt auf dem Polster
  const sp = wpos('spine_03', new THREE.Vector3());
  root.position.y += BENCH.padTop + 0.135 - sp.y;
  root.position.z += -0.05 - sp.z;
  root.updateWorldMatrix(true, true);
  aim('neck_01', 'head', D(0, 0.1, -1)); // Kopf liegt auf der Bank
  for (const s of [1, -1]) {
    const L = s > 0 ? '_l' : '_r';
    aim('thigh' + L, 'calf' + L, D(0.2 * s, -0.42, 1));
    aim('calf' + L, 'foot' + L, D(0.06 * s, -1, -0.12));
    aim('foot' + L, 'ball' + L, D(0.12 * s, -0.25, 1));
  }
  // Hantel: unten auf der Brust, oben gestreckte Arme
  const nip = wpos('spine_03', new THREE.Vector3());
  BENCH.barZ = nip.z - 0.02;
  const ease = 0.5 - 0.5 * Math.cos(t * Math.PI * 2);
  const barY = BENCH.padTop + 0.36 + ease * 0.33;
  for (const s of [1, -1]) {
    const L = s > 0 ? '_l' : '_r';
    const S = wpos('upperarm' + L, new THREE.Vector3());
    const L1 = bones['lowerarm' + L].position.length(), L2 = bones['hand' + L].position.length();
    const T = D(BENCH.grip * s, barY - 0.088, BENCH.barZ - 0.026);   // Handgelenk: Stange liegt im Handballen
    const d = Math.min(T.distanceTo(S), (L1 + L2) * 0.999);
    const dir = T.clone().sub(S).normalize();
    const a = (L1 * L1 - L2 * L2 + d * d) / (2 * d), h = Math.sqrt(Math.max(L1 * L1 - a * a, 0));
    const pole = D(0.55 * s, -1, 0.25); pole.sub(dir.clone().multiplyScalar(pole.dot(dir))).normalize();
    const E = S.clone().add(dir.clone().multiplyScalar(a)).add(pole.multiplyScalar(h));
    aim('upperarm' + L, 'lowerarm' + L, E.clone().sub(S));
    aim('lowerarm' + L, 'hand' + L, T.clone().sub(E));
    const hd = D(0.04 * s, 1, -0.12);
    aim('hand' + L, 'middle_01' + L, hd);
    // Unterarm so drehen, dass die Handfläche zu den Füßen zeigt (Obergriff)
    for (let it = 0; it < 3; it++) {
      const fa = wpos('hand' + L, new THREE.Vector3()).sub(wpos('lowerarm' + L, new THREE.Vector3())).normalize();
      const n = palmNormal(L, s).projectOnPlane(fa).normalize(), want = D(0, 0, 1).projectOnPlane(fa).normalize();
      const ang = Math.atan2(n.clone().cross(want).dot(fa), n.dot(want));
      twist('lowerarm' + L, ang);
      aim('hand' + L, 'middle_01' + L, hd);
    }
    curl(L, s, 1);
  }
  bench.bar.position.set(0, barY, BENCH.barZ);
}
let poseT = 0, poseBlend = 1, poseFrom = null;
function snapshot() { const o = {}; for (const n in bones) o[n] = [bones[n].quaternion.clone(), bones[n].position.clone()]; return o; }
function applyPose(p, instant) {
  poseFrom = instant ? null : snapshot();
  poseBlend = instant ? 1 : 0;
  state.pose = p;
  bench.group.visible = p === 'bench';
  ringTarget = p === 'bench' ? 2.0 : 1;
  if (p === 'bench' && !state.ex) setEx('bench');
  setView(p === 'bench' ? 'bench' : 'front');
}
function updatePose(dt) {
  if (!avatar) return;
  poseT += dt;
  if (state.pose === 'bench') benchPose((poseT / 3.2) % 1); else standPose();
  if (poseBlend < 1 && poseFrom) {
    poseBlend = Math.min(1, poseBlend + dt / 0.7);
    const k = poseBlend * poseBlend * (3 - 2 * poseBlend);
    for (const n in bones) { bones[n].quaternion.slerpQuaternions(poseFrom[n][0], bones[n].quaternion.clone(), k); bones[n].position.lerpVectors(poseFrom[n][1], bones[n].position.clone(), k); }
  }
  avatar.updateMatrixWorld(true);
}

/* ---------- Bank und Langhantel (prozedural) ---------- */
const bench = { group: new THREE.Group(), bar: new THREE.Group() };
function buildBench() {
  const G = bench.group; scene.add(G); G.visible = false;
  const steel = new THREE.MeshStandardMaterial({ color: 0x2b3135, metalness: 0.7, roughness: 0.42, envMapIntensity: 0.7 });
  const pad = new THREE.MeshStandardMaterial({ color: 0x15181b, metalness: 0, roughness: 0.55, envMapIntensity: 0.8 });
  const iron = new THREE.MeshStandardMaterial({ color: 0x121516, metalness: 0.3, roughness: 0.62, envMapIntensity: 0.45 });
  const chrome = new THREE.MeshStandardMaterial({ color: 0x8a9398, metalness: 1, roughness: 0.3, envMapIntensity: 0.55 });
  const box = (w, h, d, m, x, y, z) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; G.add(o); return o; };
  // Polster (abgerundet)
  const sh = new THREE.Shape(); const W = 0.29, Lp = 1.22, r = 0.05;
  sh.moveTo(-W / 2 + r, -Lp / 2); sh.lineTo(W / 2 - r, -Lp / 2); sh.quadraticCurveTo(W / 2, -Lp / 2, W / 2, -Lp / 2 + r); sh.lineTo(W / 2, Lp / 2 - r);
  sh.quadraticCurveTo(W / 2, Lp / 2, W / 2 - r, Lp / 2); sh.lineTo(-W / 2 + r, Lp / 2); sh.quadraticCurveTo(-W / 2, Lp / 2, -W / 2, Lp / 2 - r); sh.lineTo(-W / 2, -Lp / 2 + r);
  sh.quadraticCurveTo(-W / 2, -Lp / 2, -W / 2 + r, -Lp / 2);
  const pg = new THREE.ExtrudeGeometry(sh, { depth: 0.05, bevelEnabled: true, bevelThickness: 0.015, bevelSize: 0.015, bevelSegments: 4, curveSegments: 8 });
  pg.rotateX(Math.PI / 2);
  const padM = new THREE.Mesh(pg, pad); padM.position.set(0, BENCH.padTop - 0.0, 0.12); padM.castShadow = padM.receiveShadow = true; G.add(padM);
  box(0.12, 0.05, 1.1, steel, 0, BENCH.padTop - 0.095, 0.12);
  // Beine
  for (const z of [-0.36, 0.62]) {
    box(0.06, BENCH.padTop - 0.12, 0.06, steel, 0, (BENCH.padTop - 0.12) / 2, z);
    box(0.46, 0.05, 0.07, steel, 0, 0.025, z);
    for (const x of [-0.21, 0.21]) box(0.07, 0.02, 0.09, pad, x, 0.01, z);
  }
  // Ständer mit Ablagen
  for (const s of [1, -1]) {
    const x = 0.52 * s, z = -0.62;
    box(0.06, 1.12, 0.06, steel, x, 0.56, z);
    box(0.06, 0.05, 0.5, steel, x, 0.025, z);
    box(0.07, 0.06, 0.1, steel, x, 0.98, z + 0.06);
    box(0.07, 0.1, 0.03, steel, x, 1.02, z + 0.115);
    box(0.06, 0.06, 0.06, steel, x, 1.15, z);
  }
  box(1.1, 0.05, 0.05, steel, 0, 0.12, -0.62);
  // Langhantel
  const B = bench.bar; G.add(B);
  const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.0145, 0.0145, 1.32, 20), chrome); rod.rotation.z = Math.PI / 2; B.add(rod);
  for (const s of [1, -1]) {
    const sleeve = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 0.44, 24), chrome); sleeve.rotation.z = Math.PI / 2; sleeve.position.x = s * 0.88; B.add(sleeve);
    const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.03, 24), chrome); collar.rotation.z = Math.PI / 2; collar.position.x = s * 0.675; B.add(collar);
    const plate = (R, w, x) => {
      const pts = [[0.026, -w / 2], [R * 0.32, -w / 2], [R * 0.36, -w * 0.32], [R * 0.86, -w * 0.32], [R * 0.9, -w / 2], [R, -w / 2], [R, w / 2], [R * 0.9, w / 2], [R * 0.86, w * 0.32], [R * 0.36, w * 0.32], [R * 0.32, w / 2], [0.026, w / 2]]
        .map(([a, b]) => new THREE.Vector2(a, b));
      const pl = new THREE.Mesh(new THREE.LatheGeometry(pts, 48), iron); pl.rotation.z = Math.PI / 2; pl.position.x = x; pl.castShadow = true; B.add(pl);
    };
    plate(0.225, 0.052, s * 0.72); plate(0.225, 0.052, s * 0.776); plate(0.16, 0.035, s * 0.82);
  }
  B.traverse(o => { if (o.isMesh) o.castShadow = true; });
}

/* ---------- Kamera-Ansichten ---------- */
let camAnim = null, ringTarget = 1, ringScale = 1;
const VIEWS = {
  front: { az: -0.2, el: 0.13, dist: 4.9, target: [0, 0.9, 0] },
  side: { az: -Math.PI / 2, el: 0.13, dist: 4.9, target: [0, 0.9, 0] },
  back: { az: Math.PI - 0.15, el: 0.14, dist: 4.9, target: [0, 0.9, 0] },
  bench: { az: -0.45, el: 0.55, dist: 4.1, target: [0, 0.6, -0.25], wide: true },
};
function setView(name, instant) {
  const v = VIEWS[name];
  const t = new THREE.Vector3(...v.target);
  const dist = v.dist * (v.wide && camera.aspect < 0.8 ? 1.3 : 1);   // Bank im Hochformat: etwas weiter weg
  const p = new THREE.Vector3(Math.sin(v.az) * Math.cos(v.el), Math.sin(v.el), Math.cos(v.az) * Math.cos(v.el)).multiplyScalar(dist).add(t);
  if (instant) { camera.position.copy(p); controls.target.copy(t); controls.update(); camAnim = null; return; }
  camAnim = { p0: camera.position.clone(), t0: controls.target.clone(), p1: p, t1: t, k: 0 };
  document.querySelectorAll('[data-view]').forEach(b => b.classList.toggle('on', b.dataset.view === name));
}

/* ---------- Antippen: Muskelgruppe finden ---------- */
const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
let down = null;
canvas.addEventListener('pointerdown', e => { down = { x: e.clientX, y: e.clientY, t: performance.now() }; });
canvas.addEventListener('pointerup', e => {
  if (!down || !body) return;
  const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y);
  if (moved > 8 || performance.now() - down.t > 500) { down = null; return; }
  down = null;
  ndc.set(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  const hit = ray.intersectObject(body, false)[0];
  if (!hit) { select(null); return; }
  const geo = body.geometry, A = geo.getAttribute('groupsA'), B = geo.getAttribute('groupsB'), C = geo.getAttribute('groupsC');
  const w = new Array(9).fill(0);
  for (const i of [hit.face.a, hit.face.b, hit.face.c]) {
    w[0] += A.getX(i); w[1] += A.getY(i); w[2] += A.getZ(i); w[3] += A.getW(i);
    w[4] += B.getX(i); w[5] += B.getY(i); w[6] += B.getZ(i); w[7] += B.getW(i); w[8] += C.getX(i);
  }
  const best = w.indexOf(Math.max(...w));
  select(w[best] > 0.6 ? GROUPS[best] : null);   // Summe über 3 Ecken, also Ø > 0,2
});
const tip = document.getElementById('tip');
function select(g) {
  state.sel = g;
  applyGlow();
  document.querySelectorAll('.sl[data-g]').forEach(el => el.classList.toggle('sel', el.dataset.g === g));
  if (!g) { tip.hidden = true; return; }
  tip.hidden = false;
  document.getElementById('tipName').textContent = gLabel(g);
  document.getElementById('tipVal').textContent = state.groups[g] + ' %';
  selFlash = 1;
}
let selFlash = 0;

/* ---------- Bedienung ---------- */
function setEx(ex) {
  state.ex = ex;
  document.querySelectorAll('[data-ex]').forEach(b => b.classList.toggle('on', b.dataset.ex === ex));
  applyGlow();
}
document.querySelectorAll('[data-ex]').forEach(b => b.addEventListener('click', () => setEx(b.dataset.ex)));
document.querySelectorAll('[data-view]').forEach(b => b.addEventListener('click', () => setView(state.pose === 'bench' && b.dataset.view === 'front' ? 'bench' : b.dataset.view)));
document.querySelectorAll('[data-pose]').forEach(b => b.addEventListener('click', () => {
  document.querySelectorAll('[data-pose]').forEach(x => x.classList.toggle('on', x === b));
  if (state.pose !== b.dataset.pose) applyPose(b.dataset.pose);
}));
const panel = document.getElementById('panel'), grip = document.getElementById('grip');
const phone = () => innerWidth < 900;
// Auf dem Handy startet das Bedienfeld eingeklappt: sichtbar bleiben Ansicht, Pose und Übungen
function layoutPanel() {
  const chips = panel.querySelector('.chips');
  panel.style.setProperty('--peek', (chips.offsetTop + chips.offsetHeight + 14) + 'px');
}
function setPanel(open) {
  panel.classList.toggle('closed', !open); grip.setAttribute('aria-expanded', String(open));
}
grip.addEventListener('click', () => setPanel(panel.classList.contains('closed')));
layoutPanel(); setPanel(!phone());
addEventListener('resize', layoutPanel);
// Figur über dem Bedienfeld zentrieren (verschobener Bildausschnitt statt kleinerer Figur)
let viewOff = 0, viewOffX = 0;
function coveredBottom() {
  if (!phone()) return 0;
  const r = panel.getBoundingClientRect();
  return Math.max(0, Math.min(innerHeight - r.top, innerHeight * 0.42));
}
function bindSlider(input, out, get, set) {
  const upd = () => { input.value = get(); out.textContent = get(); input.style.setProperty('--p', get() + '%'); };
  input.addEventListener('input', () => { set(+input.value); upd(); applyBody(); if (state.sel) select(state.sel); });
  upd(); return upd;
}
const updaters = [];
updaters.push(bindSlider(document.getElementById('sMuscle'), document.getElementById('vMuscle'), () => state.muscle, v => { state.muscle = v; }));
updaters.push(bindSlider(document.getElementById('sFat'), document.getElementById('vFat'), () => state.fat, v => { state.fat = v; }));
const gwrap = document.getElementById('groups');
for (const g of GROUPS) {
  const l = document.createElement('label'); l.className = 'sl'; l.dataset.g = g;
  l.innerHTML = `<span>${gLabel(g)}</span><input type="range" min="0" max="100"><b></b>`;
  gwrap.appendChild(l);
  updaters.push(bindSlider(l.querySelector('input'), l.querySelector('b'), () => state.groups[g], v => { state.groups[g] = v; }));
}
document.getElementById('reset').addEventListener('click', () => {
  state.muscle = DEF.muscle; state.fat = DEF.fat; for (const g of GROUPS) state.groups[g] = DEF.group;
  updaters.forEach(u => u()); applyBody(); setEx(''); select(null);
});

/* ---------- Schleife ---------- */
const fpsEl = document.getElementById('fps');
let last = performance.now(), acc = 0, frames = 0, lowCount = 0;
const camAz = new THREE.Vector3();
function frame(now) {
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  U.uTime.value = now / 1000;
  U.uGlowK.value += ((state.ex ? 1 : 0) - U.uGlowK.value) * Math.min(1, dt * 5);
  U.uSelK.value += ((state.sel ? 1 : 0) - U.uSelK.value) * Math.min(1, dt * 8);
  if (camAnim) {
    camAnim.k = Math.min(1, camAnim.k + dt / 0.8);
    const k = 1 - Math.pow(1 - camAnim.k, 3);
    camera.position.lerpVectors(camAnim.p0, camAnim.p1, k); controls.target.lerpVectors(camAnim.t0, camAnim.t1, k);
    if (camAnim.k >= 1) camAnim = null;
  }
  const off = coveredBottom() * 0.5 - (phone() ? 18 : 0);
  const offX = !phone() && !panel.classList.contains('closed') ? 200 : 0;   // Desktop: Mitte der freien Fläche
  if (Math.abs(off - viewOff) > 0.5 || Math.abs(offX - viewOffX) > 0.5) {
    viewOff += (off - viewOff) * Math.min(1, dt * 8);
    viewOffX += (offX - viewOffX) * Math.min(1, dt * 8);
    camera.setViewOffset(innerWidth, innerHeight, viewOffX, viewOff, innerWidth, innerHeight);
  }
  controls.update();
  // Licht-Rig folgt der Kamera um die Hochachse
  camAz.copy(camera.position).sub(controls.target);
  rig.rotation.y = Math.atan2(camAz.x, camAz.z);
  keyTarget.position.copy(controls.target);
  ringScale += (ringTarget - ringScale) * Math.min(1, dt * 4);
  ring.scale.setScalar(ringScale);
  updatePose(dt);
  composer.render(dt);
  frames++; acc += dt;
  if (acc >= 1) {
    const fps = frames / acc; fpsEl.textContent = Math.round(fps);
    if (fps < 45 && pixelRatio > 1) { if (++lowCount >= 2) { pixelRatio = Math.max(1, pixelRatio - 0.25); resize(); lowCount = 0; } } else lowCount = 0;
    frames = 0; acc = 0;
  }
  requestAnimationFrame(frame);
}
resize();
setView('front', true);
requestAnimationFrame(frame);
load().catch(e => { loadTxt.textContent = 'Fehler beim Laden: ' + e.message; console.error(e); });

/* Offline: eigener Service Worker nur für diesen Ordner (Scope ./), unabhängig von der App */
if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('./sw.js', { scope: './' }).catch(() => {});
