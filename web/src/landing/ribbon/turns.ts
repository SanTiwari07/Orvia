const UP = Math.PI / 2;

/**
 * For each change of shape: the way the tail sets off before it, and after it. A full turn added or
 * taken away here decides which way the ribbon uncurls, so it always takes the short way round.
 * The last number says which end moves first: 0 for the tail, 1 for the end that leads to the star.
 */
export const TURNS: [from: number, to: number, first: 0 | 1][] = [
  [UP, Math.PI * 2, 0], // logo to voice. The tail lies down first, so it never stands up behind the headline
  [0, -UP, 1], // voice to path
  [-UP, 0, 1], // path to gate
  [0, UP * 0.7, 1], // gate to question mark
  [UP * 0.7, UP - Math.PI * 2, 1], // question mark to logo
];
