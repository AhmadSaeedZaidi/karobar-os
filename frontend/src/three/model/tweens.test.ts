import { describe, expect, it } from 'vitest';
import { Tweens } from './tweens';

const DT = 1 / 60;
const LAMBDA = 6;

function settle(tweens: Tweens): void {
  for (let i = 0; i < 300; i += 1) {
    if (!tweens.step(DT, LAMBDA)) {
      return;
    }
  }
}

function value(tweens: Tweens, id: string): number {
  const values = tweens.read(id);
  if (!values) {
    throw new Error(`No values for ${id}`);
  }
  return values[0];
}

describe('Tweens', () => {
  it('starts a new item at its start value and eases it to the target', () => {
    const tweens = new Tweens();
    tweens.sync(['a'], [[1]], [[0]], false);
    expect(tweens.read('a')).toEqual([0]);
    expect(tweens.step(DT, LAMBDA)).toBe(true);
    expect(value(tweens, 'a')).toBeGreaterThan(0);
    settle(tweens);
    expect(tweens.read('a')).toEqual([1]);
  });

  it('starts a new item at its target when no start value is given', () => {
    const tweens = new Tweens();
    tweens.sync(['a'], [[1]], null, false);
    expect(tweens.read('a')).toEqual([1]);
    expect(tweens.step(DT, LAMBDA)).toBe(false);
  });

  it('keeps the place of an item when the list order changes', () => {
    const tweens = new Tweens();
    tweens.sync(['a', 'b'], [[0], [1]], null, false);
    tweens.step(DT, LAMBDA);
    const before = value(tweens, 'b');
    tweens.sync(['b', 'a'], [[0], [1]], null, false);
    expect(value(tweens, 'b')).toBe(before);
    expect(value(tweens, 'a')).toBe(0);
  });

  it('retargets an item that is already there', () => {
    const tweens = new Tweens();
    tweens.sync(['a'], [[0]], null, false);
    tweens.sync(['a'], [[2]], null, false);
    expect(tweens.read('a')).toEqual([0]);
    tweens.step(DT, LAMBDA);
    expect(value(tweens, 'a')).toBeGreaterThan(0);
    settle(tweens);
    expect(tweens.read('a')).toEqual([2]);
  });

  it('snaps every item to its target when asked', () => {
    const tweens = new Tweens();
    tweens.sync(['a'], [[1]], [[0]], true);
    expect(tweens.read('a')).toEqual([1]);
    expect(tweens.step(DT, LAMBDA)).toBe(false);
  });

  it('snaps an item that is already there when asked', () => {
    const tweens = new Tweens();
    tweens.sync(['a'], [[0]], null, false);
    tweens.sync(['a'], [[1]], null, true);
    expect(tweens.read('a')).toEqual([1]);
  });

  it('drops an item that left the list', () => {
    const tweens = new Tweens();
    tweens.sync(['a', 'b'], [[0], [1]], null, false);
    tweens.sync(['a'], [[0]], null, false);
    expect(tweens.read('b')).toBeUndefined();
  });

  it('reports that nothing moves once every item has settled', () => {
    const tweens = new Tweens();
    tweens.sync(['a', 'b'], [[1], [2]], [[0], [0]], false);
    expect(tweens.step(DT, LAMBDA)).toBe(true);
    settle(tweens);
    expect(tweens.step(DT, LAMBDA)).toBe(false);
    expect(tweens.read('a')).toEqual([1]);
    expect(tweens.read('b')).toEqual([2]);
  });
});
