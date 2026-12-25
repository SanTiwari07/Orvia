import { Vector2, Vector4, type Material } from 'three';

const MOST = 8;
/** How much of the ribbon is left behind words. Low enough for dark text to stay easy to read. */
const LEFT = 0.06;

/**
 * Keeps the page readable. Wherever the ribbon passes behind words it softens to a pale mist, so
 * elements marked `data-words` are never fighting with it, at any screen width.
 */
export function makeWords(tall: number) {
  const uniforms = { uWords: { value: Array.from({ length: MOST }, () => new Vector4()) }, uWordCount: { value: 0 }, uWordView: { value: new Vector2(1, 1) } };
  const found = [...document.querySelectorAll<HTMLElement>('[data-words]')].map((e) => ({ e, left: 0, right: 0 }));

  /** The words themselves are often much narrower than the element that holds them. */
  const measure = () => {
    for (const f of found) {
      const box = f.e.getBoundingClientRect();
      let left = box.right, right = box.left;
      const take = (r: DOMRect) => { if (r.width > 1) { left = Math.min(left, r.left); right = Math.max(right, r.right); } };
      const walk = document.createTreeWalker(f.e, NodeFilter.SHOW_TEXT);
      const range = document.createRange();
      while (walk.nextNode()) { range.selectNodeContents(walk.currentNode); for (const r of range.getClientRects()) take(r); }
      f.e.querySelectorAll('.btn, summary').forEach((b) => take(b.getBoundingClientRect()));
      f.left = left - box.left; f.right = box.right - right;
    }
  };

  return {
    measure,
    /** Called once a frame. Only words that can be seen are sent to the graphics chip. */
    step(height: number, buffer: { width: number; height: number }) {
      let n = 0;
      for (const f of found) {
        const r = f.e.getBoundingClientRect();
        if (r.bottom < -40 || r.top > height + 40 || n === MOST) continue;
        const left = r.left + f.left, right = r.right - f.right;
        uniforms.uWords.value[n++].set(((left + right) / 2 / height) * tall, ((r.top + r.bottom) / 2 / height) * tall, ((right - left) / 2 / height) * tall, (r.height / 2 / height) * tall);
      }
      uniforms.uWordCount.value = n;
      uniforms.uWordView.value.set(buffer.width, buffer.height);
    },
    /** Teaches a material to fade behind the words. */
    fade<M extends Material>(material: M): M {
      material.transparent = true;
      material.onBeforeCompile = (shader) => {
        Object.assign(shader.uniforms, uniforms);
        shader.fragmentShader = shader.fragmentShader
          // Seen exactly from its edge, the clear coat covers the colour but has nothing to show, which left a line of black dots.
          .replace('#include <clearcoat_normal_fragment_begin>', /* glsl */ `#include <clearcoat_normal_fragment_begin>
            #ifdef USE_CLEARCOAT
              vec3 toEye = normalize(vViewPosition);
              clearcoatNormal = normalize(clearcoatNormal + toEye * max(0.0, 0.3 - dot(clearcoatNormal, toEye)));
            #endif`)
          .replace('void main() {', /* glsl */ `
            uniform vec4 uWords[${MOST}]; uniform int uWordCount; uniform vec2 uWordView;
            float clearOfWords() {
              vec2 at = vec2(gl_FragCoord.x, uWordView.y - gl_FragCoord.y) * (${tall.toFixed(1)} / uWordView.y);
              float clear = 1.0;
              for (int i = 0; i < ${MOST}; i++) {
                if (i >= uWordCount) break;
                vec2 past = max(abs(at - uWords[i].xy) - uWords[i].zw, 0.0);
                clear *= smoothstep(0.05, 1.0, length(past * vec2(0.8, 1.7))); // a longer fade sideways than up and down
              }
              return clear;
            }
            void main() {`)
          .replace('#include <fog_fragment>', `gl_FragColor.a *= mix(${LEFT.toFixed(2)}, 1.0, clearOfWords());\n#include <fog_fragment>`);
      };
      return material;
    },
  };
}
