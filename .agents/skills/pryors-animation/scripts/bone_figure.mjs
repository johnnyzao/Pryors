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
const radius = n => /head/.test(n) ? 7 : /spine|pelvis/.test(n) ? 6 : /thigh|calf/.test(n) ? 4.5 : /arm/.test(n) ? 3.4 : /index|middle|ring|pinky|thumb/.test(n) ? .9 : 2.2;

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
    upperarm_l: [15, 15, 140], upperarm_r: [-15, -15, 140], lowerarm_l: [20, 15, 115], lowerarm_r: [-20, 10, 115],
    thigh_l: [9, 0, 90], thigh_r: [-9, 0, 90], pelvis: [0, 0, 95], neck_01: [0, 0, 150] };
  const get = n => J[n];
  near(handFacing(get, 'l').palm[2], -1, 'left palm'); near(handFacing(get, 'r').palm[2], -1, 'right palm');
  const read = readBody(get);
  near(read.shoulderTurn, 45, 'shoulder turn'); near(read.hipTurn, 0, 'hip turn'); near(read.leanForward, 0, 'lean');
  console.log('bone_figure: ok');
}
