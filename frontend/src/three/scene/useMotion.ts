import { useFrame, useThree } from '@react-three/fiber';
import { useLayoutEffect, useRef } from 'react';
import type { Damped } from '../model/motion';
import { dampStep } from '../model/motion';
import { Tweens } from '../model/tweens';

/** The longest time step one frame may add, so a paused tab does not make a value jump. */
export const MAX_STEP = 0.1;

/**
 * Eases one number toward a target. `apply` receives the current value.
 * `from` is the value on the first render. With reduced motion the number is put on its target at once.
 */
export function useDamped(
  target: number,
  lambda: number,
  reducedMotion: boolean,
  apply: (value: number) => void,
  from = target
): void {
  const state = useRef<Damped>({ value: from, target });
  const applyRef = useRef(apply);
  const invalidate = useThree((state3d) => state3d.invalidate);

  useLayoutEffect(() => {
    applyRef.current = apply;
  });

  useLayoutEffect(() => {
    const damped = state.current;
    damped.target = target;
    if (reducedMotion) {
      damped.value = target;
      applyRef.current(target);
    }
    invalidate();
  }, [target, reducedMotion, invalidate]);

  useFrame((_, delta) => {
    const damped = state.current;
    if (!reducedMotion) {
      dampStep(damped, lambda, Math.min(delta, MAX_STEP));
    }
    applyRef.current(damped.value);
  });
}

/**
 * Eases a set of values per item id. `write` receives the current values of every item, in the
 * order of `ids`, each time they change. With reduced motion every item is put on its target at once.
 */
export function useTweens(
  ids: readonly string[],
  targets: readonly (readonly number[])[],
  start: readonly (readonly number[] | undefined)[] | null,
  reducedMotion: boolean,
  lambda: number,
  write: (values: number[][]) => void
): void {
  const tweens = useRef<Tweens | null>(null);
  if (!tweens.current) {
    tweens.current = new Tweens();
  }
  const writeRef = useRef(write);
  const finalWrite = useRef(false);
  const invalidate = useThree((state3d) => state3d.invalidate);

  useLayoutEffect(() => {
    writeRef.current = write;
  });

  useLayoutEffect(() => {
    const store = tweens.current as Tweens;
    store.sync(ids, targets, start, reducedMotion);
    writeRef.current(ids.map((id) => store.read(id) ?? []));
    finalWrite.current = true;
    invalidate();
  });

  useFrame((_, delta) => {
    const store = tweens.current as Tweens;
    if (reducedMotion) {
      return;
    }
    const moving = store.step(Math.min(delta, MAX_STEP), lambda);
    // The step that puts every value on its target reports no movement. It still has to be written.
    if (!moving && !finalWrite.current) {
      return;
    }
    writeRef.current(ids.map((id) => store.read(id) ?? []));
    finalWrite.current = moving;
    invalidate();
  });
}
