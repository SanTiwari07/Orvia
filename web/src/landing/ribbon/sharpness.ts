const LOWEST = 0.75;
const STRUGGLING = 0.024; // seconds for one frame

/**
 * Decides how sharply to draw. A struggling computer gets fewer pixels, as long as that helps. If it
 * does not, the limit is somewhere else, such as Safari's 30 frames a second in Low Power Mode, so
 * the sharp picture comes back and stays.
 */
export function makeSharpness(start: number) {
  let ratio = start, sharper = 0, before = 0, limit = 0;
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
      if (each <= STRUGGLING || ratio <= LOWEST || each <= limit * 1.3) return false;
      before = each;
      sharper = ratio;
      ratio = Math.max(LOWEST, ratio * 0.8);
      return true;
    },
  };
}
