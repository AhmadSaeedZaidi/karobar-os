/** A value that eases toward a target. */
export interface Damped {
  value: number;
  target: number;
}

/** Wraps a value into [0, period). */
export function wrap(value: number, period: number): number {
  if (value >= 0 && value < period) {
    return value;
  }
  return value - Math.floor(value / period) * period;
}

/**
 * Eases `state.value` toward `state.target` at a rate that does not depend on the frame rate.
 * Returns true while the value is still moving.
 */
export function dampStep(state: Damped, lambda: number, dt: number, epsilon = 1e-3): boolean {
  const gap = state.target - state.value;
  if (Math.abs(gap) <= epsilon) {
    state.value = state.target;
    return false;
  }
  state.value += gap * (1 - Math.exp(-lambda * dt));
  return true;
}

/**
 * Eases a position on a closed loop toward a target, always taking the short way round.
 * Returns true while the value is still moving.
 */
export function loopStep(state: Damped, period: number, lambda: number, dt: number, epsilon = 1e-3): boolean {
  let gap = wrap(state.target - state.value, period);
  if (gap > period / 2) {
    gap -= period;
  }
  if (Math.abs(gap) <= epsilon) {
    state.value = state.target;
    return false;
  }
  state.value = wrap(state.value + gap * (1 - Math.exp(-lambda * dt)), period);
  return true;
}

/**
 * Moves a position on a closed loop toward a target at no more than `speed` units per second,
 * always taking the short way round. The move eases in over the last stretch.
 * Returns true while the value is still moving.
 */
export function travelStep(
  state: Damped,
  period: number,
  speed: number,
  lambda: number,
  dt: number,
  epsilon = 1e-3,
): boolean {
  let gap = state.target - state.value;
  gap -= Math.round(gap / period) * period;
  const limit = speed * dt;
  if (Math.abs(gap) <= limit || Math.abs(gap) <= epsilon) {
    state.value = state.target;
    return false;
  }
  const step = Math.min(limit, Math.abs(gap) * lambda * dt);
  if (Math.abs(gap) - step <= epsilon) {
    state.value = state.target;
    return false;
  }
  state.value = wrap(state.value + Math.sign(gap) * step, period);
  return true;
}
