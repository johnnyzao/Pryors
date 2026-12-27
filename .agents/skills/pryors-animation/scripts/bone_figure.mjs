// Bone figure and body reading for PRYORS animation studies.
// Component space in cm: X is the character's left, Y forward, Z up. `get(name)` returns a joint position.
// `node bone_figure.mjs` runs a self-check. No dependencies: pass your own THREE to `boneFigure`.
const sub = (a, b) => a.map((v, i) => v - b[i]);
const len = a => Math.hypot(...a);
const unit = a => a.map(v => v / (len(a) || 1));
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const deg = r => r * 180 / Math.PI;

// Where the hand really faces. Taken from the joints, never from an assumed local axis.
export function handFacing(get, side) {
  const thumbSide = unit(sub(get('index_01_' + side), get('pinky_01_' + side)));
  const knuckles = unit(sub(get('middle_01_' + side), get('hand_' + side)));
  const palm = unit(cross(thumbSide, knuckles)).map(v => side === 'l' ? v : -v);
  return { palm, thumbSide, knuckles };
}

// Degrees. Turns are positive toward the character's right (left side forward).
export function readBody(get) {
  const l = get('upperarm_l'), r = get('upperarm_r'), hl = get('thigh_l'), hr = get('thigh_r');
  const spine = sub(get('neck_01'), get('pelvis'));
  const elbow = s => {
    const a = unit(sub(get('lowerarm_' + s), get('upperarm_' + s))), b = unit(sub(get('hand_' + s), get('lowerarm_' + s)));
    return deg(Math.acos(Math.max(-1, Math.min(1, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]))));
  };
  return {
    shoulderTurn: deg(Math.atan2(l[1] - r[1], l[0] - r[0])),
    hipTurn: deg(Math.atan2(hl[1] - hr[1], hl[0] - hr[0])),
    leanForward: deg(Math.atan2(spine[1], spine[2])),
    leanLeft: deg(Math.atan2(spine[0], spine[2])),
    leftShoulderRaised: deg(Math.atan2(l[2] - r[2], Math.hypot(l[0] - r[0], l[1] - r[1]))),
    elbowBend: { l: elbow('l'), r: elbow('r') },
  };
}

const SKIP = /twist|ik_|_ik|correct|metacarpal|^root$|bulge|_in_|_out_|_fwd_|_bck_|half/i;
const FINGERS = ['thumb', 'index', 'middle', 'ring', 'pinky'];
const radius = n => /head/.test(n) ? 7 : /spine|pelvis/.test(n) ? 6 : /thigh|calf/.test(n) ? 4.5 : /arm/.test(n) ? 3.4 : /index|middle|ring|pinky|thumb/.test(n) ? .9 : 2.2;
const add = (a, b) => a.map((v, i) => v + b[i]);
const mul = (a, k) => a.map(v => v * k);
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

// Midline dorsal and palmar surface markers along each finger, plus a larger landmark on the middle joint (_02).
// Pure geometry helper (no THREE dependency) so finger twist, palm facing and grip penetration stand out in close-up.
export function fingerSamples(get, side, { radiusCm = 0.82, perPhalanx = 2 } = {}) {
  const { palm, thumbSide } = handFacing(get, side);
  const flexAxis = side === 'l' ? thumbSide : mul(thumbSide, -1);
  const out = [];
  for (const f of FINGERS) {
    const p1 = get(`${f}_01_${side}`), p2 = get(`${f}_02_${side}`), p3 = get(`${f}_03_${side}`);
    if (!p1 || !p2 || !p3) continue;
    const d23 = sub(p3, p2);
    const p4 = get(`${f}_04_${side}`) || add(p3, mul(d23, 0.75));
    const pts = [p1, p2, p3, p4];
    const rScale = f === 'thumb' ? 1.15 : f === 'pinky' ? 0.85 : 1.0;
    for (let s = 0; s < 3; s++) {
      const a = pts[s], b = pts[s + 1], dir = unit(sub(b, a));
      let palmar;
      if (f === 'thumb') {
        const inward = unit(add(palm, mul(thumbSide, -0.6)));
        const proj = sub(inward, mul(dir, dot(inward, dir)));
        palmar = len(proj) > 1e-4 ? unit(proj) : unit(cross(flexAxis, dir));
      } else {
        const c = cross(flexAxis, dir);
        palmar = len(c) > 1e-4 ? unit(c) : palm;
      }
      const r = radiusCm * rScale * (1 - s * 0.1);
      for (let k = 0; k < perPhalanx; k++) {
        const t = (k + 0.5) / perPhalanx;
        const c = add(a, mul(sub(b, a), t));
        out.push({ finger: f, side, role: 'palmar', kind: 'sample', pos: add(c, mul(palmar, r)) });
        out.push({ finger: f, side, role: 'dorsal', kind: 'sample', pos: add(c, mul(palmar, -r)) });
      }
      if (s === 1) {
        const jr = radiusCm * rScale * 0.95;
        out.push({ finger: f, side, role: 'palmar', kind: 'joint', pos: add(a, mul(palmar, jr)) });
        out.push({ finger: f, side, role: 'dorsal', kind: 'joint', pos: add(a, mul(palmar, -jr)) });
      }
    }
  }
  return out;
}

// Three.js overlay for close-up hand inspection: red midline dots (dorsal/palmar) and blue _02 joint landmarks.
export function fingerMarkers(T, names, side = 'both', { place = p => [p[0], p[2], p[1]], radiusCm = 0.82, perPhalanx = 2, surfaces = 'both' } = {}) {
  const index = Object.fromEntries(names.map((n, i) => [n, i]));
  const sides = side === 'both' ? ['l', 'r'] : [side];
  const group = new T.Group();
  const sampleMat = new T.MeshStandardMaterial({ color: 0xb83a32, roughness: 0.5 });
  const jointMat = new T.MeshStandardMaterial({ color: 0x2d62b8, roughness: 0.45 });
  const sphere = new T.SphereGeometry(1, 10, 8);
  const pool = [];
  const ensure = count => {
    while (pool.length < count) {
      const m = new T.Mesh(sphere, sampleMat);
      group.add(m);
      pool.push(m);
    }
  };
  return {
    group,
    pose(positions) {
      const get = n => (index[n] !== undefined ? positions[index[n]] : null);
      const samples = [];
      for (const s of sides) {
        if (!get(`hand_${s}`) || !get(`index_01_${s}`) || !get(`middle_01_${s}`) || !get(`pinky_01_${s}`)) continue;
        for (const item of fingerSamples(get, s, { radiusCm, perPhalanx })) {
          if (surfaces === 'both' || item.role === surfaces) samples.push(item);
        }
      }
      ensure(samples.length);
      for (let i = 0; i < pool.length; i++) {
        const m = pool[i];
        if (i >= samples.length) { m.visible = false; continue; }
        const item = samples[i];
        m.visible = true;
        m.material = item.kind === 'joint' ? jointMat : sampleMat;
        m.scale.setScalar(item.kind === 'joint' ? 0.28 : 0.16);
        m.position.fromArray(place(item.pos));
      }
    },
  };
}

// Left limb amber, right limb blue, trunk bone. `place` maps component space to the scene (default: Y up, Z forward).
export function boneFigure(T, names, parents, place = p => [p[0], p[2], p[1]]) {
  const group = new T.Group(), up = new T.Vector3(0, 1, 0), a = new T.Vector3(), b = new T.Vector3(), d = new T.Vector3();
  const paint = c => new T.MeshStandardMaterial({ color: c, roughness: .6 });
  const left = paint(0xe8b86d), right = paint(0x7ab0d4), trunk = paint(0xd9d2c5), joint = paint(0x3b3632);
  const rod = new T.CylinderGeometry(1, 1, 1, 12), ball = new T.SphereGeometry(1, 14, 10), parts = [];
  names.forEach((name, i) => {
    if (SKIP.test(name)) return;
    let p = parents[i];
    while (p >= 0 && SKIP.test(names[p])) p = parents[p];
    const knob = new T.Mesh(ball, /^head$/.test(name) ? trunk : joint);
    knob.scale.setScalar(/^head$/.test(name) ? 10 : radius(name) * .95);
    group.add(knob);
    const bone = p >= 0 ? new T.Mesh(rod, /_l$/.test(name) ? left : /_r$/.test(name) ? right : trunk) : null;
    if (bone) group.add(bone);
    parts.push({ i, p, knob, bone, r: p >= 0 ? Math.min(radius(name), radius(names[p])) : 1 });
  });
  return {
    group,
    pose(positions) {
      for (const { i, p, knob, bone, r } of parts) {
        b.fromArray(place(positions[i])); knob.position.copy(b);
        if (!bone) continue;
        a.fromArray(place(positions[p])); d.subVectors(b, a);
        const size = d.length(); bone.visible = size > .4;
        if (!bone.visible) continue;
        bone.position.addVectors(a, b).multiplyScalar(.5);
        bone.scale.set(r, size, r);
        bone.quaternion.setFromUnitVectors(up, d.divideScalar(size));
      }
    },
  };
}

if (typeof process !== 'undefined' && process.argv?.[1]?.endsWith('bone_figure.mjs')) {
  const near = (x, y, what) => { if (Math.abs(x - y) > 1e-6) throw new Error(`${what}: ${x} instead of ${y}`); };
  // Both hands reach forward, palms down, thumbs toward the middle.
  const J = { hand_l: [20, 40, 110], middle_01_l: [20, 50, 110], index_01_l: [17, 50, 110], pinky_01_l: [23, 50, 110],
    hand_r: [-20, 40, 110], middle_01_r: [-20, 50, 110], index_01_r: [-17, 50, 110], pinky_01_r: [-23, 50, 110],
    index_02_l: [17, 54, 110], index_03_l: [17, 57, 110],
    index_02_r: [-17, 54, 110], index_03_r: [-17, 57, 110],
    upperarm_l: [15, 15, 140], upperarm_r: [-15, -15, 140], lowerarm_l: [20, 15, 115], lowerarm_r: [-20, 10, 115],
    thigh_l: [9, 0, 90], thigh_r: [-9, 0, 90], pelvis: [0, 0, 95], neck_01: [0, 0, 150] };
  const get = n => J[n];
  near(handFacing(get, 'l').palm[2], -1, 'left palm'); near(handFacing(get, 'r').palm[2], -1, 'right palm');
  const read = readBody(get);
  near(read.shoulderTurn, 45, 'shoulder turn'); near(read.hipTurn, 0, 'hip turn'); near(read.leanForward, 0, 'lean');
  for (const side of ['l', 'r']) {
    const pts = fingerSamples(get, side);
    near(pts.length, 14, `${side} index marker count`);
    const palmar = pts.find(p => p.role === 'palmar' && p.kind === 'joint');
    const dorsal = pts.find(p => p.role === 'dorsal' && p.kind === 'joint');
    if (!(palmar.pos[2] < 110 && dorsal.pos[2] > 110)) throw new Error(`${side} palmar/dorsal Z inverted`);
  }
  console.log('bone_figure: ok');
}
