import { useFrame, useThree } from '@react-three/fiber';
import { useCallback, useLayoutEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { BELL, COUNTER, PHONE } from '../model/layout';
import type { ShopModel } from '../model/shop';
import { Box } from './Box';
import type { ActiveCue } from './cue';
import { geometries, materials } from './materials';
import { SLIP, slipY, SPIKE } from './places';
import { MAX_STEP, useDamped, useTweens } from './useMotion';

export const MAX_SLIPS = 5;

const SWING_SECONDS = 4;

/** The angle of the bell `t` seconds after it starts to ring. */
export function swingAt(t: number): number {
  return 0.5 * Math.exp(-1.6 * t) * Math.sin(9 * t);
}

const matrix = new THREE.Matrix4();
const position = new THREE.Vector3();
const scale = new THREE.Vector3();
const turn = new THREE.Quaternion();
const UP = new THREE.Vector3(0, 1, 0);

interface CounterProps {
  model: ShopModel;
  cue: ActiveCue | null;
  reducedMotion: boolean;
  onSelect?: (target: string) => void;
}

/** The counter with the phone, the spike of approval slips and the bell. */
export function CounterView({ model, cue, reducedMotion, onSelect }: CounterProps) {
  const body = COUNTER.height - 0.04;
  return (
    <group name="counter">
      <Box position={[COUNTER.x, body / 2, COUNTER.z]} size={[COUNTER.width, body, COUNTER.depth]} material={materials.wood} cast receive />
      <Box
        position={[COUNTER.x, COUNTER.height - 0.02, COUNTER.z]}
        size={[COUNTER.width + 0.06, 0.04, COUNTER.depth + 0.06]}
        material={materials.stone}
        cast
        receive
      />
      <Phone phone={model.phone} cue={cue} reducedMotion={reducedMotion} onSelect={onSelect} />
      <Spike slips={Math.min(MAX_SLIPS, model.bell.pending)} reducedMotion={reducedMotion} />
      <Bell cue={cue} reducedMotion={reducedMotion} onSelect={onSelect} />
    </group>
  );
}

interface PhoneProps {
  phone: ShopModel['phone'];
  cue: ActiveCue | null;
  reducedMotion: boolean;
  onSelect?: (target: string) => void;
}

/** The phone stands for the conversations. Its bubble opens for an inbound message and closes when the reply goes out. */
function Phone({ phone, cue, reducedMotion, onSelect }: PhoneProps) {
  const bubble = useRef<THREE.Group>(null);
  const [open, setOpen] = useState(false);
  const id = cue?.id ?? 0;
  const kind = cue?.cue.kind;

  useLayoutEffect(() => {
    if (kind === 'inbound') {
      setOpen(true);
    } else if (kind === 'reply') {
      setOpen(false);
    }
  }, [id, kind]);

  const apply = useCallback((value: number) => {
    const group = bubble.current;
    if (!group) {
      return;
    }
    group.visible = value > 0.02;
    group.scale.setScalar(Math.max(value, 0.02));
  }, []);
  useDamped(open ? 1 : 0, 9, reducedMotion, apply, 0);

  const select = useCallback(() => onSelect?.('phone'), [onSelect]);

  return (
    <group name="phone" position={[PHONE.x, COUNTER.height, PHONE.z]} onClick={select}>
      <Box position={[0, 0.012, -0.06]} size={[0.3, 0.024, 0.22]} material={materials.steelDark} cast />
      <group position={[0, 0.28, -0.07]} rotation={[-0.3, 0, 0]}>
        <Box position={[0, 0, 0]} size={[0.27, 0.5, 0.03]} material={materials.ink} cast />
        <Box
          position={[0, 0, 0.017]}
          size={[0.235, 0.45, 0.004]}
          material={phone.attached ? materials.screenOn : materials.screenOff}
        />
      </group>
      <group ref={bubble} name="phone-bubble" position={[0.04, 0.7, 0.02]}>
        <Box position={[0, 0, 0]} size={[0.42, 0.2, 0.02]} material={materials.bubble} cast />
        <Box position={[-0.12, -0.13, 0]} size={[0.07, 0.08, 0.02]} material={materials.bubble} />
      </group>
    </group>
  );
}

interface BellProps {
  cue: ActiveCue | null;
  reducedMotion: boolean;
  onSelect?: (target: string) => void;
}

/** The bell stands for the pending approvals. It swings once for each new request. */
function Bell({ cue, reducedMotion, onSelect }: BellProps) {
  const swing = useRef<THREE.Group>(null);
  const rung = useRef(0);
  const elapsed = useRef(SWING_SECONDS);
  const invalidate = useThree((state3d) => state3d.invalidate);
  const id = cue?.id ?? 0;
  const ring = cue?.cue.kind === 'ring';

  useLayoutEffect(() => {
    if (ring && rung.current !== id) {
      rung.current = id;
      elapsed.current = 0;
    }
    invalidate();
  }, [id, ring, invalidate]);

  useFrame((_, delta) => {
    const group = swing.current;
    if (!group) {
      return;
    }
    if (reducedMotion || elapsed.current >= SWING_SECONDS) {
      group.rotation.z = 0;
      return;
    }
    elapsed.current += Math.min(delta, MAX_STEP);
    group.rotation.z = elapsed.current >= SWING_SECONDS ? 0 : swingAt(elapsed.current);
    invalidate();
  });

  const select = useCallback(() => onSelect?.('bell'), [onSelect]);

  return (
    <group name="bell-stand" position={[BELL.x, COUNTER.height, BELL.z]} onClick={select}>
      <Box position={[-0.16, 0.24, 0]} size={[0.045, 0.48, 0.045]} material={materials.woodDark} cast />
      <Box position={[-0.02, 0.47, 0]} size={[0.33, 0.04, 0.04]} material={materials.woodDark} cast />
      <group ref={swing} name="bell" position={[0.09, 0.45, 0]}>
        <mesh geometry={geometries.bell} material={materials.brass} position={[0, -0.17, 0]} scale={[0.14, 0.24, 0.14]} castShadow />
        <mesh geometry={geometries.sphere} material={materials.steelDark} position={[0, -0.31, 0]} scale={0.04} />
      </group>
    </group>
  );
}

interface SpikeProps {
  slips: number;
  reducedMotion: boolean;
}

/** The spike holds one slip for each pending approval, up to five. */
function Spike({ slips, reducedMotion }: SpikeProps) {
  const mesh = useRef<THREE.InstancedMesh>(null);
  const ids = useMemo(() => Array.from({ length: slips }, (_, index) => `slip-${index}`), [slips]);
  const targets = ids.map((_, index) => [slipY(index)]);
  const start = ids.map((_, index) => [slipY(index) + 0.4]);

  const write = useCallback((values: number[][]) => {
    const target = mesh.current;
    if (!target) {
      return;
    }
    values.forEach(([y], index) => {
      target.setMatrixAt(
        index,
        matrix.compose(position.set(SPIKE.x, y, SPIKE.z), turn.setFromAxisAngle(UP, index * 0.45), scale.set(SLIP.width, SLIP.height, SLIP.depth))
      );
    });
    target.instanceMatrix.needsUpdate = true;
  }, []);

  useTweens(ids, targets, start, reducedMotion, 8, write);

  return (
    <group name="spike">
      <mesh
        geometry={geometries.cylinder}
        material={materials.steelDark}
        position={[SPIKE.x, COUNTER.height + 0.01, SPIKE.z]}
        scale={[0.1, 0.02, 0.1]}
        castShadow
      />
      <mesh
        geometry={geometries.cylinder}
        material={materials.steel}
        position={[SPIKE.x, COUNTER.height + 0.17, SPIKE.z]}
        scale={[0.008, 0.34, 0.008]}
      />
      <instancedMesh
        ref={mesh}
        name="slips"
        args={[geometries.box, materials.paper, MAX_SLIPS]}
        count={slips}
        frustumCulled={false}
        castShadow
      />
    </group>
  );
}
