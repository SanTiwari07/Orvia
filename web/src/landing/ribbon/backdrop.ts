import { Mesh, PlaneGeometry, ShaderMaterial, Vector2, Vector4 } from 'three';

export const RINGS = 5;

/** A soft, pale surface behind everything. A soft light follows the pointer, and now and then a faint ring crosses it, like sound. */
export function makeBackdrop() {
  const rings = Array.from({ length: RINGS }, () => new Vector4(0, 0, 99, 0));
  const material = new ShaderMaterial({
    depthTest: false, depthWrite: false, toneMapped: false,
    uniforms: { uTime: { value: 0 }, uAspect: { value: 1 }, uPage: { value: 0 }, uRings: { value: rings }, uPointer: { value: new Vector2() }, uGlow: { value: 0 } },
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 1.0, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec2 vUv;
      uniform float uTime, uAspect, uPage, uGlow;
      uniform vec2 uPointer;
      uniform vec4 uRings[${RINGS}];
      float blob(vec2 p, vec2 c, float r) { vec2 d = p - c; r *= clamp(uAspect * 0.75, 0.5, 1.0); return exp(-dot(d, d) / (r * r)); }
      void main() {
        vec2 p = (vUv - 0.5) * vec2(uAspect, 1.0);
        vec2 slope = vec2(0.0);
        for (int i = 0; i < ${RINGS}; i++) {
          vec4 r = uRings[i];
          if (r.w < 0.002) continue;
          vec2 d = p - r.xy;
          float far = length(d) + 1e-4;
          float front = far - r.z * 0.30;
          float band = exp(-front * front / 0.0016) * exp(-r.z * 1.5) * r.w;
          slope += d / far * sin(front * 62.0) * band;
        }
        // The rings bend the colours beneath them as well as catching the light.
        vec2 q = p + slope * 0.05;
        float t = uTime * 0.05;
        float side = uAspect * 0.5;
        vec3 c = vec3(0.973, 0.976, 1.0);
        c = mix(c, vec3(0.860, 0.838, 1.0), 0.95 * blob(q, vec2(side * 0.62 + 0.10 * sin(t * 3.0 + uPage), 0.24 + 0.10 * cos(t * 2.0 - uPage * 0.7)), 0.55));
        c = mix(c, vec3(0.812, 0.892, 1.0), 0.90 * blob(q, vec2(side * 0.85 * cos(uPage * 0.8 + 0.3), -0.42 + 0.12 * sin(t * 2.4)), 0.52));
        c = mix(c, vec3(0.868, 0.916, 1.0), 0.85 * blob(q, vec2(-side * 0.95 + 0.08 * cos(t * 2.0), 0.46 * cos(uPage * 0.6)), 0.48));
        c = mix(c, vec3(1.0), 0.55 * uGlow * blob(p, uPointer, 0.34));
        float light = dot(slope, normalize(vec2(-0.6, 0.8)));
        c += light * (light > 0.0 ? vec3(0.09) : vec3(0.17, 0.15, 0.06));
        float grain = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
        gl_FragColor = vec4(c + (grain - 0.5) / 200.0, 1.0);
      }`,
  });
  const mesh = new Mesh(new PlaneGeometry(2, 2), material);
  mesh.frustumCulled = false;
  mesh.renderOrder = -10;
  let next = 0;
  let last = 0;
  return {
    mesh,
    uniforms: material.uniforms,
    ring(x: number, y: number, strength: number) { rings[next].set(x, y, 0, strength); next = (next + 1) % RINGS; },
    step(now: number) { const dt = Math.min(0.05, now - last); last = now; for (const r of rings) { r.z += dt; if (r.z > 3) r.w = 0; } material.uniforms.uTime.value = now; },
  };
}
