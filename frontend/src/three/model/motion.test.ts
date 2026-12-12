import { describe, expect, it } from 'vitest';
import { dampStep, loopStep, travelStep } from './motion';

describe('dampStep', () => {
  it('moves the value toward the target', () => {
    const state = { value: 0, target: 1 };
    dampStep(state, 6, 1 / 60);
    expect(state.value).toBeGreaterThan(0);
    expect(state.value).toBeLessThan(1);
  });

  it('is frame-rate independent', () => {
    const slow = { value: 0, target: 1 };
    const fast = { value: 0, target: 1 };
    for (let i = 0; i < 30; i += 1) dampStep(slow, 6, 1 / 30);
    for (let i = 0; i < 60; i += 1) dampStep(fast, 6, 1 / 60);
    expect(fast.value).toBeCloseTo(slow.value, 6);
  });

  it('snaps to the target and reports that it has settled', () => {
    const state = { value: 0.9995, target: 1 };
    expect(dampStep(state, 6, 1 / 60)).toBe(false);
    expect(state.value).toBe(1);
  });

  it('reports that it is still moving before it settles', () => {
    expect(dampStep({ value: 0, target: 1 }, 6, 1 / 60)).toBe(true);
  });
});

describe('loopStep', () => {
  it('takes the short way round the loop', () => {
    const state = { value: 0.5, target: 9.5 };
    loopStep(state, 10, 6, 1);
    expect(state.value).toBeGreaterThan(9.5);
    expect(state.value).toBeLessThan(10);
  });

  it('keeps the value inside the loop', () => {
    const state = { value: 9.9, target: 0.1 };
    for (let i = 0; i < 120; i += 1) loopStep(state, 10, 6, 1 / 60);
    expect(state.value).toBe(0.1);
  });

  it('reports that it has settled at the target', () => {
    const state = { value: 3, target: 3 };
    expect(loopStep(state, 10, 6, 1 / 60)).toBe(false);
  });
});

describe('travelStep', () => {
  const period = 13.9;

  it('never moves faster than the speed limit', () => {
    const state = { value: 0, target: 5 };
    expect(travelStep(state, period, 3, 6, 1 / 60)).toBe(true);
    expect(state.value).toBeGreaterThan(0);
    expect(state.value).toBeLessThanOrEqual(0.05 + 1e-9);
  });

  it('arrives exactly at the target', () => {
    const state = { value: 0, target: 5 };
    let moving = true;
    let frames = 0;
    while (moving && frames < 1000) {
      moving = travelStep(state, period, 3, 6, 1 / 60);
      frames += 1;
    }
    expect(state.value).toBe(5);
    expect(frames).toBeLessThan(200);
  });

  it('takes the short way round the loop', () => {
    const state = { value: 1, target: 13.5 };
    travelStep(state, period, 3, 6, 1 / 60);
    expect(state.value).toBeLessThan(1);
  });

  it('settles at the target without wrapping', () => {
    const state = { value: 13.85, target: 13.9 };
    let moving = true;
    let frames = 0;
    while (moving && frames < 1000) {
      moving = travelStep(state, period, 3, 6, 1 / 60);
      frames += 1;
    }
    expect(state.value).toBe(13.9);
  });
});
