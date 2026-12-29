// The 3D roof. One unit is one metre. Built into ../roof.js by build.sh.
import * as THREE from 'three';
import sky from './tex/sky.jpg';
import env from './tex/env.jpg';
import grit from './tex/grit.jpg';
import gritN from './tex/grit_n.jpg';
import brick from './tex/brick.jpg';
import brickN from './tex/brick_n.jpg';
import ply from './tex/ply.jpg';

const A = Math.PI / 6, S = Math.sin(A), C = Math.cos(A), T = Math.tan(A), EAVE = 3;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
let seed = 7;
const rnd = (a = 0, b = 1) => { seed = (seed * 16807) % 2147483647; return a + (b - a) * (seed / 2147483647); };
const pickOf = list => list[Math.floor(rnd(0, list.length))];

// Three slopes of an L-shaped roof. u runs along the eave, v runs up the slope, n points out.
const slope = (o, u, v) => ({ o, u, v, n: new THREE.Vector3().crossVectors(u, v), at(a, b, h = 0) { return o.clone().addScaledVector(u, a).addScaledVector(v, b).addScaledVector(this.n, h); } });
const MAIN = slope(V(0, EAVE, 4), V(1, 0, 0), V(0, S, -C));
const LEFT = slope(V(0, EAVE, 0), V(0, 0, 1), V(C, S, 0));
const RIGHT = slope(V(5, EAVE, 0), V(0, 0, -1), V(-C, S, 0));

// Where each problem sits, and the camera for it: position and target (m = phone).
export const SPOTS = {
  chimney: { at: MAIN.at(-1.32, 2.98, .06), n: MAIN.n, r: .4 },
  shingles: { at: MAIN.at(-4.12, 2.2, .03), n: MAIN.n, r: .66 },
  valley: { at: V(1.0, EAVE + T + .09, 3.0), n: V(-S, 2 * C, S).normalize(), r: .5 },
  gutter: { at: V(-2.7, 2.77, 4.5), n: V(0, .25, 1).normalize(), r: .46 },
};
const VIEWS = {
  hero: { p: [-5.6, 5.0, 12.6], t: [-.2, 6.0, 1.5], mp: [-6.4, 5.4, 15], mt: [-1.6, 6.35, 1.5] },
  chimney: { p: [.35, 6.05, 4.1], t: [-2.0, 4.95, 1.2], mp: [.5, 6.5, 5.0], mt: [-1.45, 4.55, 1.3] },
  shingles: { p: [-5.3, 5.55, 4.75], t: [-4.45, 4.0, 2.1], mp: [-4.9, 6.2, 5.0], mt: [-4.15, 3.75, 2.1] },
  valley: { p: [-.9, 5.4, 5.6], t: [.72, 3.72, 2.9], mp: [-.8, 6.1, 6.1], mt: [.95, 3.25, 3.0] },
  gutter: { p: [-4.7, 3.55, 6.5], t: [-3.0, 2.75, 4.3], mp: [-4.3, 3.7, 7.3], mt: [-2.9, 2.35, 4.3] },
  whole: { p: [-4.6, 5.5, 12.4], t: [1.5, 4.35, 1.2], mp: [-4.6, 6.6, 21], mt: [-1.75, 1.0, 1.5] },
};
export const ORDER = ['hero', 'chimney', 'shingles', 'valley', 'gutter', 'whole'];

export async function createRoof(canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.2;
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(34, 1, .1, 200);
  scene.fog = new THREE.Fog(0x9ea7ab, 14, 60);

  const loader = new THREE.TextureLoader(), aniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const load = async (src, colour, wrap = THREE.RepeatWrapping) => {
    const t = await loader.loadAsync(src);
    if (colour) t.colorSpace = THREE.SRGBColorSpace;
    t.wrapS = t.wrapT = wrap; t.anisotropy = aniso;
    return t;
  };
  const M = THREE.MirroredRepeatWrapping;
  const [tSky, tEnv, tGrit, tGritN, tBrick, tBrickN, tPly] = await Promise.all([load(sky, 1, THREE.ClampToEdgeWrapping), load(env, 1), load(grit, 1, M), load(gritN, 0, M), load(brick, 1), load(brickN, 0), load(ply, 1)]);

  tEnv.mapping = THREE.EquirectangularReflectionMapping;
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromEquirectangular(tEnv).texture;
  scene.environmentIntensity = 1.25;
  pm.dispose(); tEnv.dispose();

  // The photo covers 180 degrees across, and from 81 degrees up to 81 degrees below the horizon.
  const dome = new THREE.Mesh(new THREE.SphereGeometry(120, 48, 32, Math.PI, Math.PI, Math.PI * .05, Math.PI * .9), new THREE.MeshBasicMaterial({ map: tSky, side: THREE.BackSide, fog: false, depthWrite: false }));
  tSky.repeat.x = -1; tSky.offset.x = 1; dome.renderOrder = -1;
  scene.add(dome);

  const key = new THREE.DirectionalLight(0xfff1df, 2.1);
  key.position.set(-11, 10.5, 5); key.target.position.set(-.5, 3.5, 2.5); key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 5; key.shadow.bias = -.0004; key.shadow.normalBias = .012;
  Object.assign(key.shadow.camera, { left: -8, right: 8, top: 7, bottom: -6, near: 1, far: 30 });
  scene.add(key, key.target);

  const time = { value: 0 };
  const NOISE = `float h2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
  float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}`;

  // Shingles: real stone-grit photo, cut cleanly at the valley, with water running down.
  const shingleMat = gable => {
    const m = new THREE.MeshStandardMaterial({ map: tGrit, normalMap: tGritN, normalScale: new THREE.Vector2(1.5, 1.5), roughness: .8 });
    m.customProgramCacheKey = () => 'shingle' + gable;
    m.onBeforeCompile = s => {
      s.uniforms.uTime = time;
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;')
        .replace('#include <uv_vertex>', `#include <uv_vertex>
          vec2 sz=vec2(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz));
          vMapUv=position.xy*sz*1.9+instanceMatrix[3].xz*vec2(3.31,5.17); vNormalMapUv=vMapUv;
          vW=(modelMatrix*instanceMatrix*vec4(position,1.)).xyz;`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vW; uniform float uTime;\n${NOISE}`)
        .replace('#include <map_fragment>', `
          float gh=${T.toFixed(5)}*(2.5-abs(vW.x-2.5)), mh=${T.toFixed(5)}*(4.-vW.z);
          if(${gable ? 'mh-gh>-.045' : 'gh-mh>-.045'}) discard;
          if(vW.z>5.54||abs(vW.x)>6.44) discard;
          vec2 fl=${gable ? 'vec2(vW.z,(vW.x<2.5?1.:-1.)*vW.x)' : 'vec2(vW.x,-vW.z)'};
          float run=smoothstep(.5,.72,ns(vec2(fl.x*11.+ns(fl*3.)*1.6,fl.y*1.3+uTime*1.1)))*smoothstep(.3,.6,ns(fl*vec2(2.1,.35)+4.));
          #include <map_fragment>
          diffuseColor.rgb*=1.9*mix(.8,1.18,ns(fl*vec2(.9,.5)))*mix(1.,.66,run);`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=mix(.6+.2*ns(fl*2.3),.24,run);');
    };
    return m;
  };
  const box = new THREE.BoxGeometry(1, 1, 1), m4 = new THREE.Matrix4(), basis = new THREE.Matrix4(), q = new THREE.Quaternion(), col = new THREE.Color();
  const instanced = (geo, mat, items, shadow = true) => {
    const mesh = new THREE.InstancedMesh(geo, mat, items.length);
    items.forEach(([p, quat, s, c], i) => { mesh.setMatrixAt(i, m4.compose(p, quat, s)); if (c !== undefined) mesh.setColorAt(i, col.set(c)); });
    mesh.castShadow = mesh.receiveShadow = shadow; mesh.frustumCulled = false;
    scene.add(mesh);
    return mesh;
  };
  const turn = (sl, tilt = 0, spin = 0) => q.setFromRotationMatrix(basis.makeBasis(sl.u, sl.v, sl.n)).clone().multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(tilt, 0, spin)));
  const TONES = ['#8f9498', '#7f858a', '#9b9d9d', '#74797e', '#a39e97', '#868d93', '#696f75'];
  const ROW = .145;
  // Rows that have lost shingles: row number, from, to.
  const torn = { 13: [-4.32, -3.86], 14: [-4.6, -3.72], 15: [-4.5, -3.62], 16: [-4.34, -3.9] };
  const lay = (sl, u0, u1, vMax, gaps = {}) => {
    const out = [], rows = Math.ceil((vMax + .4) / ROW);
    for (let r = 0; r < rows; r++) {
      for (let u = u0 - rnd(0, .2), high = r % 2; u < u1; high = !high) {
        const w = rnd(.11, .27), mid = u + w / 2, gap = gaps[r];
        u += w;
        if (gap && mid > gap[0] && mid < gap[1]) continue;
        const th = high ? rnd(.013, .017) : rnd(.006, .008), lift = rnd(0, .01);
        out.push([sl.at(mid, -.4 + r * ROW + .15 - (high ? rnd(0, .006) : 0), .006 + th / 2 + (high ? .003 : 0)), turn(sl, -.032 - lift), V(w + .002, .3, th), pickOf(TONES)]);
      }
    }
    return out;
  };
  const main = lay(MAIN, -6.4, 6.4, 4.44, torn);
  // Two loose shingles that slid down.
  main.push([MAIN.at(-3.95, 1.15, .035), turn(MAIN, -.05, .42), V(.3, .3, .012), '#8b9094'], [MAIN.at(-4.62, 1.55, .04), turn(MAIN, -.09, -.2), V(.24, .3, .012), '#7a8085']);
  instanced(box, shingleMat(false), main);
  instanced(box, shingleMat(true), [...lay(LEFT, 1.1, 5.5, 2.7), ...lay(RIGHT, -5.5, -1.1, 2.7)]);

  // Ridge caps.
  const caps = [], cap = (sl, a, v) => caps.push([sl.at(a, v, .046), turn(sl, 0, 0), V(.235, .2, .012), pickOf(TONES)]);
  const BACK = slope(V(0, EAVE, -4), V(-1, 0, 0), V(0, S, C));
  for (let x = -6.35; x < 6.4; x += .19) { cap(MAIN, x, 4.535); cap(BACK, -x, 4.535); }
  for (let z = 1.55; z < 5.5; z += .19) { cap(LEFT, z, 2.805); cap(RIGHT, -z, 2.805); }
  instanced(box, new THREE.MeshStandardMaterial({ map: tGrit, normalMap: tGritN, roughness: .62 }), caps).castShadow = false; // the two sides would shade each other black

  // Boards under the shingles.
  const felt = new THREE.MeshStandardMaterial({ color: 0x1b1d1f, roughness: .55 });
  const plate = (sl, a, b, w, h, mat, n = 0, th = .02) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, th), mat);
    m.position.copy(sl.at(a, b, n - th / 2)); m.quaternion.copy(turn(sl)); m.castShadow = m.receiveShadow = true; scene.add(m); return m;
  };
  plate(MAIN, 0, 2.11, 12.8, 5.02, felt); plate(BACK, 0, 2.11, 12.8, 5.02, felt);
  plate(LEFT, 3.5, 1.24, 4, 3.28, felt); plate(RIGHT, -3.5, 1.24, 4, 3.28, felt);
  const tear = new THREE.Shape(Array.from({ length: 46 }, (_, i) => { const t = i / 46 * Math.PI * 2, k = 1 + rnd(-.07, .07) + .1 * Math.sin(t * 3 + 1); return new THREE.Vector2(Math.cos(t) * .4 * k, Math.sin(t) * .24 * k); }));
  tPly.repeat.set(1.3, 1.3);
  const wood = new THREE.Mesh(new THREE.ShapeGeometry(tear), new THREE.MeshStandardMaterial({ map: tPly, color: 0x8f7f6e, roughness: .42 }));
  wood.position.copy(MAIN.at(-4.13, 1.88, .004)); wood.quaternion.copy(turn(MAIN)); wood.receiveShadow = true; scene.add(wood);

  // Metal: valley, chimney flashing, gutters.
  const zinc = new THREE.MeshStandardMaterial({ color: 0x8f979a, metalness: .75, roughness: .44 });
  const dull = zinc.clone(); dull.color.set(0x656d70);
  const strip = (pts, mat) => {
    const g = new THREE.BufferGeometry().setFromPoints(pts); g.setIndex([0, 1, 2, 2, 1, 3]); g.computeVertexNormals();
    const m = new THREE.Mesh(g, mat); m.receiveShadow = true; scene.add(m);
  };
  const zinc2 = zinc.clone(); zinc2.side = THREE.DoubleSide;
  for (const f of [t => [t, -1], t => [5 - t, 1]]) {
    const at = (t, dx, dz, up) => { const [x, d] = f(t); return V(x + d * dx, EAVE + T * t + up, 4 - t + dz); };
    strip([at(-.38, 0, 0, .008), at(-.38, .26, 0, .008), at(2.5, 0, 0, .008), at(2.5, .26, 0, .008)], zinc2);
    strip([at(-.38, 0, 0, .008), at(-.38, 0, .26, .008), at(2.5, 0, 0, .008), at(2.5, 0, .26, .008)], zinc2);
  }

  // Chimney.
  const CX = -1.62, CZ = 1.2, CW = .92, CD = .68, brickMat = new THREE.MeshStandardMaterial({ map: tBrick, normalMap: tBrickN, normalScale: new THREE.Vector2(1.4, 1.4), color: 0xffffff, roughness: .7 });
  const stackGeo = new THREE.BoxGeometry(CW, 2.4, CD);
  { const p = stackGeo.attributes.position, n = stackGeo.attributes.normal, uv = stackGeo.attributes.uv; for (let i = 0; i < p.count; i++) uv.setXY(i, (Math.abs(n.getX(i)) > .5 ? p.getZ(i) : p.getX(i)) * .92 + .5, p.getY(i) * .92); }
  const solid = (geo, mat, x, y, z) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; scene.add(m); return m; };
  solid(stackGeo, brickMat, CX, 5.15, CZ);
  const stone = new THREE.MeshStandardMaterial({ map: tGrit, normalMap: tGritN, color: 0xd9d6cf, roughness: .75 });
  solid(new THREE.BoxGeometry(CW + .16, .09, CD + .16), stone, CX, 6.38, CZ);
  solid(new THREE.BoxGeometry(CW + .06, .06, CD + .06), stone, CX, 6.31, CZ);
  solid(new THREE.CylinderGeometry(.13, .15, .34, 32, 1, true), new THREE.MeshStandardMaterial({ color: 0x9a5a41, roughness: .8, side: THREE.DoubleSide }), CX, 6.58, CZ);
  const roofY = z => EAVE + T * (4 - z), FZ = CZ + CD / 2;
  for (const side of [-1, 1]) for (let i = 0; i < 6; i++) {
    const z = FZ - .06 - i * .115;
    if (side > 0 && i === 1) continue; // one step has fallen off
    const m = solid(new THREE.BoxGeometry(.006, .17, .15), zinc, CX + side * (CW / 2 + .007 + i % 2 * .003), roofY(z) + .1, z);
    m.rotation.x = side > 0 && i === 0 ? .16 : 0;
    const foot = plate(MAIN, CX + side * (CW / 2 + .055), (4 - z) / C, .11, .15, dull, .036 + i * .001, .004); foot.castShadow = false;
  }
  // Front metal: the left half is sound, the right half has lifted.
  const apron = (x, w, lift, spin) => {
    const g = new THREE.Group(), up = new THREE.Mesh(new THREE.BoxGeometry(w, .15, .006), zinc), down = new THREE.Mesh(new THREE.BoxGeometry(w, .19, .006), dull);
    up.position.set(0, .075, 0); down.geometry.translate(0, -.095, 0); down.rotation.x = -(Math.PI / 2 - A) + lift;
    for (const m of [up, down]) { m.castShadow = m.receiveShadow = true; g.add(m); }
    g.position.set(x, roofY(FZ) + .035 + lift * .06, FZ + .008 + lift * .05); g.rotation.set(lift * .35, 0, spin); scene.add(g);
  };
  apron(CX - .2, .6, 0, 0); apron(CX + .26, .46, .42, -.09);

  // Gutter, open at the top and choked with needles.
  const gs = new THREE.Shape([[0, 0], [0, -.125], [.085, -.125], [.1, -.07], [.135, -.03], [.135, 0], [.122, .006], [.122, -.026], [.089, -.064], [.075, -.113], [.012, -.113], [.012, 0]].map(p => new THREE.Vector2(...p)));
  const paint = new THREE.MeshStandardMaterial({ color: 0xe4e5e1, roughness: .36 });
  const gz = 4 + .4 * C - .015, gy = EAVE - .4 * S + .012;
  const gutter = (x0, x1) => { const m = solid(new THREE.ExtrudeGeometry(gs, { depth: x1 - x0, bevelEnabled: false }), paint, x1, gy, gz); m.rotation.y = -Math.PI / 2; solid(new THREE.BoxGeometry(x1 - x0, .2, .025), paint, (x0 + x1) / 2, gy - .1, gz - .014); };
  gutter(-6.42, -.42); gutter(5.42, 6.42);
  const pipe = solid(new THREE.BoxGeometry(.085, 2.7, .07), paint, -5.75, 1.3, 3.68);
  const elbow = solid(new THREE.BoxGeometry(.08, .82, .066), paint, -5.75, 2.63, 3.99); elbow.rotation.x = 1.15; pipe.castShadow = true;

  const needles = [], leaves = [], anyQ = flat => new THREE.Quaternion().setFromEuler(new THREE.Euler(rnd(-flat, flat), rnd(0, 6.3), rnd(-flat, flat)));
  const BROWNS = ['#7a5230', '#8f6237', '#5d4026', '#a1743f', '#6b4a2b'], LEAF = ['#a8742f', '#8a5a24', '#6f4a22', '#b58a3c', '#5e4420'];
  const scatter = (p, n, l) => { for (let i = 0; i < n; i++) { const [a, f] = p(); needles.push([a, anyQ(f), V(rnd(.05, .11), .0022, .0022), pickOf(BROWNS)]); } for (let i = 0; i < l; i++) { const [a, f] = p(); a.y += .008; leaves.push([a, anyQ(f + .15), V(1, 1, 1).multiplyScalar(rnd(.6, 1.15)), pickOf(LEAF)]); } };
  const bell = () => (rnd() + rnd() + rnd()) / 3 * 2 - 1;
  scatter(() => { const t = 1.0 + bell() * .5, d = bell() * .13; return [V(t + Math.min(0, d), EAVE + T * t + .02 + rnd(0, .035) * (1 - Math.abs(d) * 5), 4 - t + Math.max(0, d)), .3]; }, 620, 46);
  scatter(() => { const t = 2.05 + bell() * .3, d = bell() * .07; return [V(t + Math.min(0, d), EAVE + T * t + .02, 4 - t + Math.max(0, d)), .3]; }, 90, 7);
  scatter(() => { const x = -2.8 + bell() * 1.5; return [V(x, gy - .02 + rnd(0, .045) * (1 - Math.abs(x + 2.8)), gz + rnd(.018, .115)), .25]; }, 1100, 80);
  scatter(() => [MAIN.at(rnd(-6, -.4), rnd(-.2, 3.6), .035), .5], 60, 16);
  instanced(box, new THREE.MeshStandardMaterial({ roughness: .5 }), needles);
  const leafShape = new THREE.Shape(); leafShape.moveTo(-.045, 0); leafShape.quadraticCurveTo(-.01, .034, .05, 0); leafShape.quadraticCurveTo(-.01, -.034, -.045, 0);
  const leafGeo = new THREE.ShapeGeometry(leafShape, 6); leafGeo.rotateX(-Math.PI / 2);
  { const p = leafGeo.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, Math.abs(p.getZ(i)) * .5 + p.getX(i) ** 2 * 3); leafGeo.computeVertexNormals(); }
  instanced(leafGeo, new THREE.MeshStandardMaterial({ roughness: .42, side: THREE.DoubleSide }), leaves);

  // Walls: overlapping boards, window frames, a lit room.
  const boards = [], gable = [], flat = new THREE.Quaternion(), lean = new THREE.Quaternion().setFromEuler(new THREE.Euler(-.05, 0, 0));
  const side = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, -Math.PI / 2, 0)).multiply(lean);
  const PALE = ['#c3c8c6', '#bdc3c2', '#c8ccc9', '#b8bfbe'];
  for (let y = 0; y < 2.8; y += .155) { boards.push([V(-2.7, y, 3.5), lean, V(5.9, .17, .02), pickOf(PALE)], [V(.3, y, 4.3), side, V(1.5, .17, .02), pickOf(PALE)]); }
  for (let y = 0; y < 4.32; y += .155) { gable.push([V(2.5, y, 5.05), lean, V(4.4, .17, .02), pickOf(PALE)]); }
  instanced(box, new THREE.MeshStandardMaterial({ roughness: .6 }), boards);
  renderer.localClippingEnabled = true; // cut the gable boards to the roof line
  instanced(box, new THREE.MeshStandardMaterial({ roughness: .6, clipShadows: true, clippingPlanes: [LEFT, RIGHT].map(sl => new THREE.Plane().setFromNormalAndCoplanarPoint(sl.n.clone().negate(), sl.at(0, 0, -.04))) }), gable);
  const glass = new THREE.MeshStandardMaterial({ color: 0x0f1518, roughness: .06, metalness: .3, envMapIntensity: 1.6 });
  const win = (x, y, z, w, h) => {
    solid(new THREE.BoxGeometry(w, h, .03), glass, x, y, z);
    for (const [dx, dy, bw, bh] of [[0, h / 2, w + .2, .1], [0, -h / 2, w + .24, .1], [-w / 2, 0, .1, h], [w / 2, 0, .1, h], [0, 0, .045, h], [0, 0, w, .045]]) solid(new THREE.BoxGeometry(bw, bh, .07), paint, x + dx, y + dy, z + .01);
  };
  win(-3.9, 1.65, 3.52, 1.3, 1.25); win(-1.5, 1.65, 3.52, 1.3, 1.25); win(2.5, 1.65, 5.07, 1.9, 1.35);
  // Corner posts and gable trim.
  for (const [x, z] of [[.24, 3.53], [-5.62, 3.5], [.3, 5.05], [4.7, 5.05]]) solid(new THREE.BoxGeometry(.12, 2.95, .12), paint, x, 1.45, z);
  for (const s of [-1, 1]) { const m = solid(new THREE.BoxGeometry(3.24, .17, .035), paint, 2.5 + s * 1.41, EAVE + T * 2.5 - 1.41 * T - .16, 5.48); m.rotation.z = -s * A; }
  const rake = solid(new THREE.BoxGeometry(.035, .17, 5), paint, -6.41, EAVE + 1.18 - .12, 2.0); rake.rotation.x = A;
  const soffit = new THREE.MeshStandardMaterial({ color: 0x9da3a2, roughness: .9 });
  solid(new THREE.BoxGeometry(6, .02, .9), soffit, -3.1, 2.74, 3.9);

  // Water going over the edge of the blocked gutter.
  const spill = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 2.9, 1, 1), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uTime: time },
    vertexShader: 'varying vec2 vUv;void main(){vUv=uv;vec3 p=position;p.z+=.1*(1.-uv.y);gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}',
    fragmentShader: `varying vec2 vUv;uniform float uTime;${NOISE}
      void main(){float d=1.-vUv.y;float x=vUv.x+(ns(vec2(vUv.x*14.,d*3.-uTime*2.))-.5)*.03*d;
      float strands=smoothstep(.52,.86,ns(vec2(x*78.,d*2.2-uTime*3.2)))+.55*smoothstep(.6,.95,ns(vec2(x*120.,d*7.-uTime*7.)));
      float lip=smoothstep(.1,0.,d)*.4;float edge=smoothstep(0.,.18,vUv.x)*smoothstep(1.,.8,vUv.x);
      float beads=mix(1.,smoothstep(.3,.7,ns(vec2(x*90.,d*30.-uTime*16.))),smoothstep(.15,.7,d));
      gl_FragColor=vec4(vec3(.86,.9,.92),clamp((strands*beads+lip)*edge*.62*(1.-d*.35),0.,.8));}`,
  }));
  spill.position.set(-2.7, gy + .012 - 1.45, gz + .138); scene.add(spill);

  // Rain: thin strips in a box that travels with the camera. Dark against the sky, bright against the roof, as in life.
  const N = 5200, R = V(11, 9, 13), pos = [], rx = [], idx = [];
  for (let i = 0; i < N; i++) { const p = [Math.random(), Math.random(), Math.random()], k = Math.random(); for (let e = 0; e < 4; e++) { pos.push(...p); rx.push(e >> 1, k, e % 2 * 2 - 1); } idx.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 2, i * 4 + 1, i * 4 + 3); }
  const rainGeo = new THREE.BufferGeometry(); rainGeo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); rainGeo.setAttribute('aE', new THREE.Float32BufferAttribute(rx, 3)); rainGeo.setIndex(idx);
  const rain = new THREE.Mesh(rainGeo, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uTime: time, uCam: { value: V(0, 0, 0) }, uR: { value: R } },
    vertexShader: `attribute vec3 aE;uniform float uTime;uniform vec3 uCam,uR;varying float vA,vSky,vX;
      void main(){vec3 p=position*uR;float sp=7.5+aE.y*3.;p.y-=uTime*sp;p.x+=uTime*1.1;p=mod(p-uCam,uR)-uR*.5+uCam;
      float len=.2+aE.y*.2;p.y-=aE.x*len;p.x+=aE.x*len*.14;vec4 mv=viewMatrix*vec4(p,1.);mv.x+=aE.z*max(.0022,-mv.z*.0009);
      vX=aE.z;vSky=smoothstep(-.02,.06,(p.y-uCam.y)/length(p-uCam));
      vA=smoothstep(.6,1.6,-mv.z)*smoothstep(7.,3.5,-mv.z)*(.4+aE.y*.6);gl_Position=projectionMatrix*mv;}`,
    fragmentShader: 'varying float vA,vSky,vX;void main(){gl_FragColor=vec4(mix(vec3(.93,.96,.98),vec3(.36,.41,.45),vSky),vA*(1.-vX*vX*.7)*mix(.62,.55,vSky));}',
  }));
  rain.frustumCulled = false; scene.add(rain);

  // Drops hitting the shingles: each point lands somewhere new every time.
  const hits = new THREE.BufferGeometry(); hits.setAttribute('position', new THREE.Float32BufferAttribute(Array.from({ length: 3600 * 3 }, Math.random), 3));
  const splash = new THREE.Points(hits, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { uTime: time, uPx: { value: 1 } },
    vertexShader: `uniform float uTime,uPx;varying float vP;${NOISE}
      void main(){float c=uTime*(1.6+position.z)+position.x*9.;vP=fract(c)*2.2;vec2 k=position.xy*37.+floor(c)*vec2(.37,.71);
      float x=mix(-6.3,6.3,h2(k)),z=mix(.1,4.3,h2(k+5.));float y=${EAVE}.+${T.toFixed(5)}*max(4.-z,2.5-abs(x-2.5));
      vec4 mv=viewMatrix*vec4(x,y+.05,z,1.);gl_Position=projectionMatrix*mv;gl_PointSize=vP>1.?0.:clamp((.05+.05*position.z)*uPx/-mv.z,2.,70.);}`,
    fragmentShader: `varying float vP;void main(){vec2 p=(gl_PointCoord-.5)*2.;float d=length(p*vec2(1.,2.1)-vec2(0.,.5));
      float ring=1.-smoothstep(.0,.16,abs(d-.15-.7*vP));float up=1.-smoothstep(.05,.16,length(p-vec2(.1,.2-1.5*vP*(1.-vP)*1.6)));
      gl_FragColor=vec4(.92,.95,.97,(ring*.5+up*.8)*(1.-vP));}`,
  }));
  splash.frustumCulled = false; scene.add(splash);

  // The marking-crayon circle the visitor draws.
  const mark = new THREE.Mesh(new THREE.PlaneGeometry(2.7, 2.7), new THREE.ShaderMaterial({
    transparent: true, depthTest: false, depthWrite: false, uniforms: { uDraw: { value: 0 } },
    vertexShader: 'varying vec2 vUv;void main(){vUv=uv*2.7-1.35;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec2 vUv;uniform float uDraw;${NOISE}
      void main(){float a=atan(vUv.x,vUv.y)/6.28318+.5;float d=length(vUv);float ink=0.;
      for(int i=0;i<2;i++){float turn=a+float(i);if(turn>uDraw*1.16)continue;
        float r=1.+(ns(vec2(turn*7.,3.))-.5)*.13+float(i)*.07-.03;float w=.034+.014*ns(vec2(turn*20.,9.));
        ink=max(ink,1.-smoothstep(w*.7,w,abs(d-r)));}
      float gr=smoothstep(.2,.5,ns(vUv*48.))*.35+.65;gl_FragColor=vec4(1.,.27,.06,ink*gr);
      #include <colorspace_fragment>
      }`,
  }));
  mark.visible = false; mark.renderOrder = 5; scene.add(mark);
  function setMark(spot) {
    const s = SPOTS[spot] || (spot === 'whole' && { at: MAIN.at(-1.9, 2.1, .1), n: MAIN.n, r: 2.35 });
    mark.visible = !!s; if (!s) return;
    mark.position.copy(s.at); mark.quaternion.setFromUnitVectors(V(0, 0, 1), s.n); mark.scale.setScalar(s.r);
  }

  // Camera path.
  const ease = x => x * x * x * (x * (x * 6 - 15) + 10), a = V(0, 0, 0), b = V(0, 0, 0), look = V(0, 0, 0);
  let w = 1, h = 1, tall = false, ratio = 1;
  const set = (v, name, part) => v.fromArray(VIEWS[name][tall ? 'm' + part : part]);
  const state = { p: 0, x: 0, y: 0, near: 0 }; // near: 1 starts close to the roof, 0 is the normal place
  function render(t) {
    time.value = t;
    const i = Math.min(ORDER.length - 2, Math.floor(state.p)), k = ease(THREE.MathUtils.clamp(state.p - i, 0, 1));
    set(a, ORDER[i], 'p'); set(b, ORDER[i + 1], 'p'); cam.position.lerpVectors(a, b, k);
    cam.position.y += Math.sin(k * Math.PI) * .5;
    set(a, ORDER[i], 't'); set(b, ORDER[i + 1], 't'); look.lerpVectors(a, b, k);
    if (state.near) { cam.position.lerp(look, state.near * .5); look.y -= state.near * 1.2; }
    const reach = cam.position.distanceTo(look) * .03;
    cam.position.x += (state.x + Math.sin(t * .32) * .9) * reach; cam.position.y -= (state.y + Math.sin(t * .23) * .5) * reach * .6;
    cam.lookAt(look); dome.position.copy(cam.position); rain.material.uniforms.uCam.value.copy(cam.position);
    renderer.render(scene, cam);
  }
  function resize(width, height, dpr = ratio) {
    w = width; h = height; ratio = dpr; tall = w / h < .85;
    renderer.setPixelRatio(ratio); renderer.setSize(w, h, false);
    cam.aspect = w / h; cam.fov = tall ? 42 : w / h < 1.4 ? 40 : 34; cam.updateProjectionMatrix();
    splash.material.uniforms.uPx.value = h * ratio / (2 * Math.tan(cam.fov * Math.PI / 360));
  }
  // The nearest problem to a tap on the screen.
  function nearest(x, y) {
    let best = null, min = Math.max(70, w * .07);
    for (const [name, s] of Object.entries(SPOTS)) { const p = s.at.clone().project(cam), d = Math.hypot((p.x + 1) / 2 * w - x, (1 - p.y) / 2 * h - y); if (d < min) { min = d; best = name; } }
    return best;
  }
  function dispose() {
    scene.traverse(o => { o.geometry?.dispose(); if (o.material) { for (const v of Object.values(o.material)) v?.isTexture && v.dispose(); o.material.dispose(); } });
    scene.environment.dispose(); renderer.dispose();
  }
  return { state, render, resize, setMark, draw: mark.material.uniforms.uDraw, nearest, dispose };
}
