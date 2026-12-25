const LOWEST = 1.25; // below this, edges look like steps on a sharp screen
const STRUGGLING = 0.024; // seconds for one frame

/**
 * Decides how sharply to draw. A struggling computer gets fewer pixels, as long as that helps. If it
 * does not, the limit is somewhere else, such as Safari's 30 frames a second in Low Power Mode, so
 * the sharp picture comes back and stays. Once it has run easily for a while, it tries the sharper picture again, and
 * waits longer each time that was too much.
 */
export function makeSharpness(start: number) {
  const lowest = Math.min(start, LOWEST);
  let ratio = start, sharper = 0, before = 0, limit = 0, easy = 0, patience = 6;
  return {
    get ratio() { return ratio; },
    /** `each` is the average time for a frame over the last second. Returns true when the ratio has changed. */
    judge(each: number): boolean {
      if (sharper) {
        const helped = each < before * 0.9;
        const back = sharper;
        sharper = 0;
        if (helped) return false;
        limit = each;
        ratio = back;
        return true;
      }
      if (each <= STRUGGLING) {
        if (ratio === start || ++easy < patience) return false;
        easy = 0;
        patience *= 4;
        ratio = Math.min(start, ratio / 0.8);
        return true;
      }
      easy = 0;
      if (ratio <= lowest || each <= limit * 1.3) return false;
      before = each;
      sharper = ratio;
      ratio = Math.max(lowest, ratio * 0.8);
      return true;
    },
  };
}
