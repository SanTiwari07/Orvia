import {
  BackSide, DoubleSide, BufferAttribute, BufferGeometry, AdditiveBlending, Color, DirectionalLight, DynamicDrawUsage, Group, HemisphereLight, Mesh, MeshBasicMaterial, MeshPhysicalMaterial,
  NeutralToneMapping, VSMShadowMap, PerspectiveCamera, PlaneGeometry, PMREMGenerator, Scene, ShaderMaterial, ShadowMaterial, SphereGeometry, TorusGeometry, WebGLRenderer,
} from 'three';
import { makeBackdrop } from './backdrop';
import { ask, ASK_STAR, clamp, ease, gated, logo, LOGO_STAR, makeBend, mix, readBend, trail, turn, unroll, wave, type Box, type Point } from './shapes';
import { makeSharpness } from './sharpness';
import { TURNS } from './turns';
import { gate, voice } from './voice';
import { makeWords } from './words';

const TALL = 10; // the screen is always this many units high
const FOV = 26;
const AROUND = 28;
/** The outline of the ribbon's cut edge. Worked out once, because every point of the ribbon uses it on every frame. */
const EDGE = Array.from({ length: AROUND + 1 }, (_, j) => {
  const w = (j / AROUND) * Math.PI * 2, cw = Math.cos(w), sw = Math.sin(w);
  return { cw, sw, e: Math.sign(cw) * Math.abs(cw) ** 0.75, g: Math.sign(sw) * Math.abs(sw) ** 0.6 };
});
const CHECKS = 6;
const FAILED_CHECK = 4;
/** How far the failed check has to be back in place before the ribbon may go through. */
const IN_PLACE = 0.93;

/** Colours along the ribbon, from the tail to the head, in the same order as the logo. */
const INK: [number, Color][] = [[0, '#4d8dff'], [0.14, '#5f7bff'], [0.28, '#7a5af8'], [0.4, '#4a2bd6'], [0.5, '#2a158c'], [0.62, '#3d22ba'], [0.82, '#5535e8'], [1, '#7a5af8']].map(([s, c]) => [s as number, new Color(c)]);
const CALLER = new Color('#4d8dff');
const STOPPED = new Color('#e0407a');
const PASSED = new Color('#17b583');
const FAILED = new Color('#e5484d');

function inkAt(s: number, out: Color) {
  const i = Math.max(1, INK.findIndex(([at]) => at >= s));
  const [[a, from], [b, to]] = [INK[i - 1], INK[i]];
  return out.copy(from).lerp(to, (s - a) / (b - a));
}

/** Large soft lamps in a pale room. They fade out towards their edges, so a highlight never has a hard corner. */
function studio(renderer: WebGLRenderer) {
  const room = new Scene();
  room.add(new Mesh(new SphereGeometry(20, 32, 16), new MeshBasicMaterial({ color: '#b9c3f5', side: BackSide })));
  const lamp = (w: number, h: number, x: number, y: number, z: number, power: number, tint = '#ffffff') => {
    const m = new Mesh(new PlaneGeometry(w * 1.5, h * 1.5), new ShaderMaterial({
      uniforms: { uTint: { value: new Color(tint).multiplyScalar(power) } }, transparent: true, depthWrite: false, blending: AdditiveBlending, side: DoubleSide,
      vertexShader: 'varying vec2 at; void main() { at = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'varying vec2 at; uniform vec3 uTint; void main() { vec2 q = at * at; float d = sqrt(sqrt(q.x * q.x + q.y * q.y)); float f = 1.0 - smoothstep(0.25, 1.0, d); gl_FragColor = vec4(uTint * f, f); }',
    }));
    m.position.set(x, y, z);
    m.lookAt(0, 0, 0);
    room.add(m);
  };
  lamp(12, 5, -4, 11, 6, 7);
  lamp(3, 14, -13, 1, 5, 4.5, '#dfe6ff');
  lamp(2.4, 12, 13, 2, 6, 5, '#e6dcff');
  lamp(16, 4, 0, -12, 4, 1.4, '#8f7bff');
  lamp(26, 26, 0, 0, -13, 2.2, '#cdd2ff'); // from behind, so the outline is light and not a dark line
  const maker = new PMREMGenerator(renderer);
  const map = maker.fromScene(room, 0.02, 0.1, 100, { size: 512 }).texture;
  maker.dispose();
  room.traverse((o) => { if (o instanceof Mesh) { o.geometry.dispose(); o.material.dispose(); } });
  return map;
}

/** A star with full, rounded faces that catch the light. It is thickest in the middle and thin at its points. */
function starGeometry() {
  const OUT = 30, AROUND = 192;
  // Above zero inside the star, 1 in the middle and 0 on its outline. It has no creases, so neither has the star.
  const inside = (x: number, y: number) => (1 - x * x - y * y) ** 3 - 46 * x * x * y * y;
  const edge = Array.from({ length: AROUND }, (_, i): [number, number] => {
    const w = (i / AROUND) * Math.PI * 2, x = Math.sin(w), y = Math.cos(w);
    let near = 0, far = 1;
    for (let k = 0; k < 40; k++) { const mid = (near + far) / 2; if (inside(x * mid, y * mid) > 0) near = mid; else far = mid; }
    return [x * near, y * near];
  });
  const n = edge.length, at: number[] = [], index: number[] = [];
  for (const side of [1, -1]) {
    const first = at.length / 3;
    for (let r = 0; r <= OUT; r++) {
      const t = Math.sin((r / OUT) * Math.PI / 2); // closer together at the edge, where it curves most
      for (const [x, y] of edge) at.push(x * t, y * t, r === OUT ? 0 : side * 0.3 * Math.sqrt(Math.max(0, inside(x * t, y * t))));
    }
    for (let r = 0; r < OUT; r++) for (let i = 0; i < n; i++) {
      const a = first + r * n + i, b = first + r * n + ((i + 1) % n), c = a + n, d = b + n;
      if (side > 0) index.push(a, c, b, b, c, d); else index.push(a, b, c, b, d, c);
    }
  }
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array(at), 3));
  g.setIndex(index);
  g.computeVertexNormals();
  return g;
}

export interface Ribbon { stop: () => void }

/**
 * One ribbon for the whole page. Elements marked `data-ribbon` say where each shape belongs, and
 * the scroll position says how far it is between two shapes. Nothing here changes the page itself.
 */
export function startRibbon(canvas: HTMLCanvasElement, onReady: () => void, onFail: () => void): Ribbon {
  const small = matchMedia('(max-width: 767px)').matches;
  const fine = matchMedia('(hover: hover) and (pointer: fine)').matches;
  const renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.toneMapping = NeutralToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = VSMShadowMap;

  const scene = new Scene();
  const camera = new PerspectiveCamera(FOV, 1, 1, 60);
  const away = TALL / 2 / Math.tan((FOV * Math.PI) / 360);
  const environment = studio(renderer);
  scene.environment = environment;
  scene.add(new HemisphereLight('#ffffff', '#b8b0ff', 0.7));
  const sun = new DirectionalLight('#ffffff', 1.5);
  sun.position.set(-3, 7, 14);
  sun.castShadow = true;
  sun.shadow.mapSize.setScalar(small ? 512 : 1024);
  sun.shadow.radius = small ? 9 : 16;
  sun.shadow.blurSamples = small ? 10 : 18;
  sun.shadow.bias = -0.0008;
  sun.shadow.normalBias = 0.04;
  scene.add(sun);

  const backdrop = makeBackdrop();
  scene.add(backdrop.mesh);
  const words = makeWords(TALL);
  const floor = new Mesh(new PlaneGeometry(60, 30), words.fade(new ShadowMaterial({ color: '#3a22c8', opacity: 0.2 })));
  floor.position.z = -2.4;
  floor.receiveShadow = true;
  scene.add(floor);

  // The ribbon
  const ALONG = small ? 240 : 420;
  const count = (ALONG + 1) * (AROUND + 1);
  const spots = new Float32Array(count * 3);
  const normals = new Float32Array(count * 3);
  const colors = new Float32Array(count * 3);
  const index: number[] = [];
  for (let i = 0; i < ALONG; i++) for (let j = 0; j < AROUND; j++) { const a = i * (AROUND + 1) + j; const b = a + AROUND + 1; index.push(a, b, a + 1, b, b + 1, a + 1); }
  const geometry = new BufferGeometry();
  for (const [name, array] of [['position', spots], ['normal', normals], ['color', colors]] as const) geometry.setAttribute(name, new BufferAttribute(array, 3).setUsage(DynamicDrawUsage));
  geometry.setIndex(index);
  const gloss = { roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.16, iridescence: 0.28, iridescenceIOR: 1.35, envMapIntensity: 0.85 };
  const ribbon = new Mesh(geometry, words.fade(new MeshPhysicalMaterial({ vertexColors: true, ...gloss })));
  ribbon.frustumCulled = false;
  ribbon.castShadow = true;
  scene.add(ribbon);

  const star = new Mesh(starGeometry(), words.fade(new MeshPhysicalMaterial({ color: '#4668ff', ...gloss, roughness: 0.2 })));
  star.castShadow = true;
  scene.add(star);

  // The safety gate: one piece for each check
  const ring = new Group();
  const pieces = Array.from({ length: CHECKS }, (_, i) => {
    const gap = 0.13;
    const piece = new Mesh(new TorusGeometry(1, 0.075, 18, 40, (Math.PI * 2) / CHECKS - gap), words.fade(new MeshPhysicalMaterial({ color: PASSED, ...gloss, roughness: 0.22 })));
    piece.rotation.z = (i / CHECKS) * Math.PI * 2 + gap / 2;
    piece.castShadow = true;
    ring.add(piece);
    return piece;
  });
  scene.add(ring);

  const find = (name: string) => document.querySelector<HTMLElement>(`[data-ribbon="${name}"]`)!;
  const el = { hero: find('hero'), call: find('call'), card: find('card'), how: find('how'), gate: find('gate'), safety: find('safety'), ask: find('ask'), questions: find('questions'), end: find('end') };
  const stops = [...document.querySelectorAll<HTMLElement>('[data-ribbon="stop"]')];

  let W = 1, H = 1, wide = 1;
  const sharpness = makeSharpness(Math.min(devicePixelRatio, 2));
  const resize = () => {
    W = canvas.clientWidth; H = canvas.clientHeight;
    if (!W || !H) return;
    wide = (W / H) * TALL;
    renderer.setPixelRatio(sharpness.ratio);
    renderer.setSize(W, H, false);
    camera.aspect = W / H;
    camera.updateProjectionMatrix();
    backdrop.uniforms.uAspect.value = W / H;
    Object.assign(sun.shadow.camera, { left: -wide * 0.65, right: wide * 0.65, top: 7, bottom: -7, near: 1, far: 30 });
    sun.shadow.camera.updateProjectionMatrix();
    words.measure();
  };
  const sizes = new ResizeObserver(resize);
  sizes.observe(canvas);
  resize();
  void document.fonts.ready.then(words.measure);

  const boxOf = (r: DOMRect): Box => {
    return { x: ((r.left + r.width / 2) / H) * TALL - wide / 2, y: TALL / 2 - ((r.top + r.height / 2) / H) * TALL, w: (r.width / H) * TALL, h: (r.height / H) * TALL };
  };

  // Pointer, eased so nothing snaps
  const aim = { x: 0, y: 0, on: 0 };
  const hand = { x: 0, y: 0, on: 0 };
  let ringAt = { x: 0, y: 0 }, ringTime = -9;
  const move = (e: PointerEvent) => {
    if (e.pointerType === 'touch') return;
    aim.x = (e.clientX / H) * TALL - wide / 2; aim.y = TALL / 2 - (e.clientY / H) * TALL; aim.on = 1;
    // One faint ripple now and then, never a trail of them.
    if (last - ringTime > 1.4 && Math.hypot(aim.x - ringAt.x, aim.y - ringAt.y) > 2.5) { ringAt = { x: aim.x, y: aim.y }; ringTime = last; backdrop.ring(aim.x / TALL, aim.y / TALL, 0.3); }
  };
  const press = (e: PointerEvent) => backdrop.ring(((e.clientX / H) * TALL - wide / 2) / TALL, 0.5 - e.clientY / H, 0.3);
  const leave = () => { aim.on = 0; };
  addEventListener('pointermove', move, { passive: true });
  addEventListener('pointerdown', press, { passive: true });
  document.documentElement.addEventListener('pointerleave', leave);

  const a: Point = { x: 0, y: 0, z: 0, twist: 0, width: 0 };
  const b: Point = { ...a };
  const line = () => Array.from({ length: ALONG + 1 }, () => ({ ...a }));
  const path = line(), here = line(), next = line();
  const bendHere = makeBend(ALONG + 1), bendNext = makeBend(ALONG + 1), share = new Float32Array(ALONG + 1);
  // Closer together at the ends, so they are properly round.
  const along = Array.from({ length: ALONG + 1 }, (_, i) => mix(i / ALONG, 0.5 - Math.cos((Math.PI * i) / ALONG) / 2, 0.75));
  const ink = along.map((s) => inkAt(s, new Color()));
  const tint = new Color();
  const spot = { x: 0, y: 0, z: 0 };
  const starFrom = { x: 0, y: 0, z: 0, size: 0 };
  const starTo = { x: 0, y: 0, z: 0, size: 0 };

  let began = 0, last = 0, stage = 0, loud = 0, caller = 0, passed = gate.passed ? 1 : 0, fixed = passed, click = 0, seen = voice.moments, jolt = 0, spin = 0, nextPulse = 0;
  let slow = 0, frames = 0, ready = false, frame = 0;

  function draw(ms: number) {
    frame = requestAnimationFrame(draw);
    if (!W || !H) return;
    began ||= ms;
    const now = (ms - began) / 1000;
    const dt = Math.min(0.05, Math.max(0.001, now - last));
    // The first seconds do not count, because the page is still loading.
    if (ready && now > 3 && now - last < 0.5) { slow += now - last; if (++frames === 60) { if (sharpness.judge(slow / 60)) resize(); slow = frames = 0; } }
    last = now;
    const chase = (from: number, to: number, speed: number) => from + (to - from) * (1 - Math.exp(-dt * speed));

    hand.x = chase(hand.x, aim.x, 7); hand.y = chase(hand.y, aim.y, 7); hand.on = chase(hand.on, aim.on, 4);
    const lookX = fine ? (hand.x / wide) * 2 * hand.on : 0;
    const lookY = fine ? (hand.y / TALL) * 2 * hand.on : 0;
    loud = chase(loud, voice.speaker ? 0.35 + voice.loudness() * 0.65 : 0, 9);
    caller = chase(caller, voice.speaker === 'caller' ? 1 : 0, 5);
    // First the failed check clicks into place, then the ribbon goes through. The other way, it backs out first.
    const was = fixed;
    fixed = chase(fixed, gate.passed || passed > 0.12 ? 1 : 0, 7);
    passed = chase(passed, gate.passed && fixed > IN_PLACE ? 1 : 0, 2.6);
    const clicked = was <= IN_PLACE && fixed > IN_PLACE;
    click = clicked ? 1 : chase(click, 0, 4);
    if (voice.moments !== seen) { seen = voice.moments; jolt = 1; spin += Math.PI / 2; }
    jolt = chase(jolt, 0, 2.2);

    // Where each shape belongs, and the scroll range in which it is held
    const scroll = window.scrollY;
    const r = Object.fromEntries(Object.entries(el).map(([k, e]) => [k, e.getBoundingClientRect()])) as Record<keyof typeof el, DOMRect>;
    const holds: [number, number][] = [
      [0, H * 0.06],
      [scroll + r.call.top - H * 0.04, scroll + r.call.bottom - H],
      [scroll + r.how.top - H * 0.45, scroll + r.how.bottom - H * 0.95],
      [scroll + r.gate.top - H * 0.8, scroll + r.gate.bottom - H * 0.42],
      [scroll + r.ask.top - H * 0.55, scroll + r.questions.bottom - H * 0.7],
      [scroll + r.end.top - H * 0.45, Infinity],
    ];
    let want = holds.length - 1;
    for (let i = 0; i < holds.length; i++) {
      const from = i ? Math.max(holds[i][0], holds[i - 1][1] + 1) : 0;
      if (scroll < from) { const before = Math.max(0, holds[i - 1][1]); want = i - 1 + clamp((scroll - before) / (from - before)); break; }
      if (scroll <= holds[i][1]) { want = i; break; }
    }
    // Jumping by a menu link should not replay every shape on the way.
    if (Math.abs(want - stage) > 1.5) stage = want - Math.sign(want - stage);
    stage = chase(stage, want, 9);
    const at = Math.min(holds.length - 2, Math.floor(stage));
    const between = stage - at;

    const boxes = { hero: boxOf(r.hero), card: boxOf(r.card), gate: boxOf(r.gate), ask: boxOf(r.ask), end: boxOf(r.end) };
    const heroSize = Math.min(boxes.hero.w * 1.02, boxes.hero.h * 1.12);
    const endSize = Math.min(boxes.end.w, boxes.end.h * 1.2);
    const askSize = Math.min(boxes.ask.w, boxes.ask.h) * 0.92;
    const gateSize = Math.min(boxes.gate.h * 0.43, boxes.gate.w * 0.36, 1.9);
    const marks = stops.map((s) => { const q = s.getBoundingClientRect(); return { x: small ? wide * 0.5 + 0.22 : ((q.left + q.width / 2) / H) * TALL - wide / 2, top: TALL / 2 - (q.top / H) * TALL, bottom: TALL / 2 - (q.bottom / H) * TALL }; });
    const page = (scroll / H) * TALL;
    const yaw = Math.sin(now * 0.42) * 0.13 + lookX * 0.28 + 0.05;
    const pitch = Math.sin(now * 0.33 + 1) * 0.07 - lookY * 0.22 + 0.1;
    const roll = scroll / H;

    const shape = (n: number, s: number, out: Point) => {
      if (n === 0) logo(s, boxes.hero, heroSize, yaw - roll * 0.45, pitch, out);
      else if (n === 1) wave(s, boxes.card, wide, now, loud + jolt * 0.5, out);
      else if (n === 2) { trail(s, marks, now, page, out); if (small) out.width *= 0.75; }
      else if (n === 3) gated(s, boxes.gate, gateSize, wide, now, ease(passed), out);
      else if (n === 4) ask(s, boxes.ask, askSize, yaw * 1.2 + 0.2, pitch, out);
      else logo(s, boxes.end, endSize, yaw + 0.2, pitch, out);
    };
    const starIn = (n: number, out: typeof starFrom) => {
      const fixed = (m: typeof LOGO_STAR, box: Box, size: number, y: number) => { Object.assign(spot, { x: m.x, y: m.y, z: m.z }); turn(spot, y, pitch); out.x = box.x + spot.x * size; out.y = box.y + spot.y * size; out.z = spot.z * size; out.size = m.size * size; };
      if (n === 0) fixed(LOGO_STAR, boxes.hero, heroSize, yaw - roll * 0.45);
      else if (n === 4) fixed(ASK_STAR, boxes.ask, askSize, yaw * 1.2 + 0.2);
      else if (n === 5) fixed(LOGO_STAR, boxes.end, endSize, yaw + 0.2);
      else if (n === 1) { out.x = Math.min(wide * 0.445, boxes.card.x + boxes.card.w * 0.5 + 0.55); out.y = boxes.card.y + boxes.card.h * 0.5 - 0.1 + Math.sin(now) * 0.08; out.z = 0; out.size = (small ? 0.3 : 0.44) * (1 + loud * 0.12 * (1 - caller)); }
      else { shape(n, 1, b); out.x = b.x + (n === 3 ? 0.68 : 0); out.y = b.y - (n === 2 ? 0.55 : 0); out.z = b.z + 0.2; out.size = 0.36; }
    };

    // First visit: the ribbon draws itself, then the star appears.
    const drawn = ease(now / 1.7);
    const popped = clamp((now - 1.25) / 0.6);
    for (let i = 0; i <= ALONG; i++) {
      const s = along[i];
      const u = s * Math.max(0.02, drawn);
      // The change of shape runs along the ribbon instead of happening everywhere at once.
      share[i] = ease(between * 1.5 - (TURNS[at][2] ? 1 - s : s) * 0.5);
      shape(at, u, here[i]);
      if (between > 0) shape(at + 1, u, next[i]);
    }
    if (between > 0) {
      readBend(here, TURNS[at][0], bendHere); readBend(next, TURNS[at][1], bendNext);
      unroll(bendHere, bendNext, share, ease(between), path);
    }
    for (let i = 0; i <= ALONG; i++) {
      const p = path[i], k = share[i], from = here[i], to = next[i];
      if (between > 0) {
        const mid = Math.sin(k * Math.PI);
        p.z = mix(from.z, to.z, k) + mid * 0.5; p.twist = mix(from.twist, to.twist, k) + mid * 0.7; p.width = mix(from.width, to.width, k);
      } else Object.assign(p, from);
      const dx = p.x - hand.x, dy = p.y - hand.y;
      const push = Math.exp(-(dx * dx + dy * dy) / 1.7) * hand.on;
      p.x += dx * push * 0.1; p.y += dy * push * 0.1; p.z += push * 0.25; p.twist += push * 0.18;
    }

    let length = 0;
    for (let i = 1; i <= ALONG; i++) length += Math.hypot(path[i].x - path[i - 1].x, path[i].y - path[i - 1].y, path[i].z - path[i - 1].z);
    const red = clamp(1 - Math.abs(stage - 3) * 2) * (1 - fixed);
    for (let i = 0; i <= ALONG; i++) {
      const s = along[i];
      const p = path[i], q = path[Math.max(0, i - 1)], n = path[Math.min(ALONG, i + 1)];
      let tx = n.x - q.x, ty = n.y - q.y, tz = n.z - q.z;
      const len = Math.hypot(tx, ty, tz) || 1; tx /= len; ty /= len; tz /= len;
      // Facing the viewer, then turned around the ribbon's own direction
      let fx = -tx * tz, fy = -ty * tz, fz = 1 - tz * tz;
      const fl = Math.hypot(fx, fy, fz) || 1; fx /= fl; fy /= fl; fz /= fl;
      const sx = ty * fz - tz * fy, sy = tz * fx - tx * fz, sz = tx * fy - ty * fx;
      const c = Math.cos(p.twist), d = Math.sin(p.twist);
      const ax = sx * c + fx * d, ay = sy * c + fy * d, az = sz * c + fz * d;
      const bx = fx * c - sx * d, by = fy * c - sy * d, bz = fz * c - sz * d;
      const cap = Math.max(0.004, (p.width * 0.5) / length);
      const end = Math.min(1, s / cap, (1 - s) / cap);
      const round = Math.sqrt(Math.max(0, 1 - (1 - end) ** 2));
      const half = Math.max(0.0005, (p.width / 2) * round), thick = Math.max(0.0005, Math.min(0.12, p.width * 0.13) * round);
      const shown = p.width > 0.02 ? 1 : 0; // thinner than this would only leave a dotted line
      tint.copy(ink[i]).lerp(CALLER, caller * 0.55 * clamp(1 - Math.abs(stage - 1))).lerp(STOPPED, red * ease((s - 0.72) / 0.28));
      for (let j = 0; j <= AROUND; j++) {
        const o = (i * (AROUND + 1) + j) * 3;
        const { cw, sw, e, g } = EDGE[j];
        spots[o] = p.x + (ax * e * half + bx * g * thick) * shown; spots[o + 1] = p.y + (ay * e * half + by * g * thick) * shown; spots[o + 2] = p.z + (az * e * half + bz * g * thick) * shown;
        const ne = cw / half, ng = sw / thick;
        const nl = Math.sqrt(ne * ne + ng * ng) || 1;
        normals[o] = (ax * ne + bx * ng) / nl; normals[o + 1] = (ay * ne + by * ng) / nl; normals[o + 2] = (az * ne + bz * ng) / nl;
        colors[o] = tint.r; colors[o + 1] = tint.g; colors[o + 2] = tint.b;
      }
    }
    for (const name of ['position', 'normal', 'color']) geometry.attributes[name].needsUpdate = true;

    starIn(at, starFrom); starIn(at + 1, starTo);
    // It keeps pace with the end of the ribbon next to it, and goes around the question mark, not across it.
    const sk = at > 1 ? share[ALONG] : ease(between), arc = Math.sin(sk * Math.PI);
    star.position.set(mix(starFrom.x, starTo.x, sk) + (at === 4 ? arc * wide * 0.09 : 0), mix(starFrom.y, starTo.y, sk) + arc * 0.5, mix(starFrom.z, starTo.z, sk) + 0.3 + arc * 1.2); // in front of the ribbon, never through it
    const near = Math.exp(-((star.position.x - hand.x) ** 2 + (star.position.y - hand.y) ** 2) / 1.2) * hand.on;
    star.scale.setScalar(Math.max(0.001, mix(starFrom.size, starTo.size, sk) * (1 - (1 - popped) ** 3) * (1 + near * 0.08 + jolt * 0.35)));
    spin = chase(spin, 0, 1.8);
    // It turns like a sparkle, facing the reader. Turning it like a coin would show its thin edge.
    star.rotation.set(lookY * -0.2, Math.sin(now * 0.7) * 0.35 + lookX * 0.25, Math.sin(now * 0.5) * 0.08 + near * 0.12 - sk * Math.PI + spin);

    // The gate stands in its own box and only exists while that box is close.
    const g = boxes.gate;
    ring.visible = !ready || (Math.abs(g.y) < TALL && stage > 2.2 && stage < 3.9); // the first frame shows it too small to see, so the graphics chip is ready for it
    if (ring.visible) {
      const size = gateSize * ease(1 - Math.abs(stage - 3) * 1.15) * (1 + click * 0.06);
      if (clicked) backdrop.ring((g.x + g.w * 0.1) / TALL, g.y / TALL, 0.55);
      ring.position.set(g.x + g.w * 0.1, g.y, 0);
      ring.scale.setScalar(Math.max(0.001, size));
      ring.rotation.set(0.08 - lookY * 0.1, 1.02 + Math.sin(now * 0.4) * 0.07 + lookX * 0.14, 0);
      pieces.forEach((m, i) => { m.material.color.copy(PASSED).lerp(FAILED, i === FAILED_CHECK ? 1 - fixed : 0); if (i === FAILED_CHECK) { const w = ((i + 0.5) / CHECKS) * Math.PI * 2; m.position.set(Math.cos(w) * 0.26 * (1 - fixed), Math.sin(w) * 0.26 * (1 - fixed), 0); } });
    }

    // Maya's voice sends its own quiet rings from the card.
    if (stage > 0.8 && stage < 1.4 && voice.speaker === 'agent' && now > nextPulse) { nextPulse = now + 1.1; backdrop.ring(boxes.card.x / TALL, boxes.card.y / TALL, 0.7); }
    if (hand.on > 0.01) backdrop.uniforms.uPointer.value.set(hand.x / TALL, hand.y / TALL);
    backdrop.uniforms.uGlow.value = hand.on;
    backdrop.uniforms.uPage.value = roll;
    backdrop.step(now);

    words.step(H, canvas);
    camera.position.set(lookX * 0.2, lookY * 0.14, away);
    camera.lookAt(0, 0, 0);
    renderer.render(scene, camera);
    if (!ready) { ready = true; onReady(); }
  }

  let primed = false;
  const start = () => { cancelAnimationFrame(frame); if (primed && !document.hidden) frame = requestAnimationFrame(draw); };
  document.addEventListener('visibilitychange', start);
  const lost = (e: Event) => { e.preventDefault(); stop(); onFail(); };
  canvas.addEventListener('webglcontextlost', lost);
  // Materials are prepared in the background first, so the page never waits for them.
  const prepared = renderer.compileAsync(scene, camera);
  void prepared.then(() => { if (!stopped) { primed = true; start(); } });

  let stopped = false;
  function stop() {
    if (stopped) return;
    stopped = true;
    cancelAnimationFrame(frame);
    sizes.disconnect();
    removeEventListener('pointermove', move);
    removeEventListener('pointerdown', press);
    document.documentElement.removeEventListener('pointerleave', leave);
    document.removeEventListener('visibilitychange', start);
    canvas.removeEventListener('webglcontextlost', lost);
    // Someone can leave while the materials are still being prepared, which needs them until it is done.
    void prepared.then(() => {
      environment.dispose();
      scene.traverse((o) => { if (o instanceof Mesh) { o.geometry.dispose(); o.material.dispose(); } });
      sun.shadow.dispose();
      renderer.dispose();
    });
  }
  return { stop };
}
