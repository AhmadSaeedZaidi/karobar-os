import { useFrame, useThree } from '@react-three/fiber';
import { useLayoutEffect, useRef } from 'react';
import * as THREE from 'three';
import type { Cue } from '../model/cues';
import { BELL, LANTERN_HOME, PHONE, RAIL, pointOnRail, railLength, railParam, slotAt, stationFront } from '../model/layout';
import type { Damped } from '../model/motion';
import { travelStep } from '../model/motion';
import type { ShopModel } from '../model/shop';
import type { ActiveCue } from './cue';
import { geometries, materials } from './materials';
import { MAX_STEP } from './useMotion';

/** How fast the lantern travels along the rail, in metres per second. */
const SPEED = 3.2;
/** How quickly it slows as it reaches a stop. */
const EASE = 5;
/** How long the light stays amber after an alert. */
const ALERT_SECONDS = 2.2;

const AMBER = 0xf59e0b;
const WARM = 0xffc46b;

/** The point of the floor the lantern travels to for a cue. */
function stopFor(cue: Cue, model: ShopModel): [number, number] {
  if (cue.kind === 'visit') {
    if (cue.target === 'phone') {
      return [PHONE.x, PHONE.z];
    }
    if (cue.target === 'bell') {
      return [BELL.x, BELL.z];
    }
    const station = model.stations.find((item) => item.key === cue.target);
    if (station) {
      return stationFront(slotAt(station.slot));
    }
  }
  return [LANTERN_HOME.x, LANTERN_HOME.z];
}

interface LanternProps {
  model: ShopModel;
  cue: ActiveCue | null;
  reducedMotion: boolean;
}

/** The agent. It hangs from the rail and travels to whatever it is working on. */
export function LanternView({ model, cue, reducedMotion }: LanternProps) {
  const group = useRef<THREE.Group>(null);
  const light = useRef<THREE.PointLight>(null);
  const travel = useRef<Damped>({ value: railParam(LANTERN_HOME.x, LANTERN_HOME.z), target: 0 });
  const alertLeft = useRef(0);
  const seen = useRef(0);
  const invalidate = useThree((state3d) => state3d.invalidate);
  const id = cue?.id ?? 0;
  const alert = cue?.cue.kind === 'alert';

  // A new cue id means a new cue. The model is read here only to find the stop of that cue.
  useLayoutEffect(() => {
    const state = travel.current;
    const [x, z] = cue ? stopFor(cue.cue, model) : [LANTERN_HOME.x, LANTERN_HOME.z];
    state.target = railParam(x, z);
    if (alert && seen.current !== id) {
      seen.current = id;
      alertLeft.current = ALERT_SECONDS;
    }
    if (reducedMotion) {
      state.value = state.target;
      const [stopX, stopZ] = pointOnRail(state.value);
      group.current?.position.set(stopX, RAIL.y, stopZ);
    }
    invalidate();
  }, [id, reducedMotion, invalidate]);

  useFrame((_, delta) => {
    const step = Math.min(delta, MAX_STEP);
    if (alertLeft.current > 0) {
      alertLeft.current = Math.max(0, alertLeft.current - step);
    }
    const moving = reducedMotion ? false : travelStep(travel.current, railLength(), SPEED, EASE, step);
    const [x, z] = pointOnRail(travel.current.value);
    group.current?.position.set(x, RAIL.y, z);
    light.current?.color.setHex(alertLeft.current > 0 ? AMBER : WARM);
    if (moving || alertLeft.current > 0) {
      invalidate();
    }
  });

  return (
    <group ref={group} name="lantern">
      <mesh geometry={geometries.box} material={materials.steelDark} position={[0, -0.07, 0]} scale={[0.02, 0.14, 0.02]} />
      <mesh geometry={geometries.cylinder} material={materials.steelDark} position={[0, -0.15, 0]} scale={[0.13, 0.025, 0.13]} castShadow />
      <mesh geometry={geometries.cylinder} material={materials.glass} position={[0, -0.3, 0]} scale={[0.085, 0.26, 0.085]} />
      <mesh geometry={geometries.cylinder} material={materials.steelDark} position={[0, -0.44, 0]} scale={[0.1, 0.025, 0.1]} castShadow />
      <pointLight ref={light} name="lantern-light" position={[0, -0.32, 0]} color={WARM} intensity={16} distance={7.5} decay={2} />
    </group>
  );
}
