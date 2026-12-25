import type { Speaker } from '../demoCall';

/**
 * What the ribbon hears. The call card writes to this and the 3D scene reads it on every frame,
 * so sound never causes a React render. Real call audio can feed the same object later.
 */
export const voice = {
  speaker: null as Speaker | null,
  /** Loudness from 0 to 1. */
  loudness: () => 0,
  /** Goes up by one at each turning point: a dropped request, then a saved booking. */
  moments: 0,
};

/** Whether the example agent in the safety section has passed. The gate opens when it has. */
export const gate = { passed: false };
