export const clamp = (v, min = 0, max = 1) => Math.min(max, Math.max(min, v));

export const lerp = (a, b, t) => a + (b - a) * t;

export const range = (v, a, b) => (b === a ? 0 : clamp((v - a) / (b - a)));

export const smoothstep = (t) => {
  const c = clamp(t);
  return c * c * (3 - 2 * c);
};

export const easeOutCubic = (t) => 1 - (1 - clamp(t)) ** 3;

export const easeInOutCubic = (t) => {
  const c = clamp(t);
  return c < 0.5 ? 4 * c * c * c : 1 - (-2 * c + 2) ** 3 / 2;
};

/**
 * Dwell-then-travel stepping for scroll stories.
 * Maps linear progress `s` in [0, 1] across `stops` evenly spaced stops and
 * returns a float position in [0, stops - 1]. Each leg holds still on its
 * starting stop for the first `dwell` fraction, then travels to the next stop
 * with an ease-in-out curve, so every stop gets a readable rest beat.
 */
export function dwellSteps(s, stops, dwell = 0.3) {
  const legs = stops - 1;
  if (legs <= 0) return 0;
  const x = clamp(s) * legs;
  const j = Math.min(legs - 1, Math.floor(x));
  return j + easeInOutCubic(range(x - j, dwell, 1));
}

/** Piecewise-linear lookup of `values` at float index `pos`. */
export function sampleStops(values, pos) {
  const last = values.length - 1;
  const p = clamp(pos, 0, last);
  const j = Math.min(last - 1, Math.floor(p));
  if (j < 0) return values[0];
  return lerp(values[j], values[j + 1], p - j);
}

export function pinProgress(el) {
  const rect = el.getBoundingClientRect();
  const vh = window.innerHeight || document.documentElement.clientHeight || 900;
  const span = Math.max(1, rect.height - vh);
  return { p: clamp(-rect.top / span), rect, vh };
}
