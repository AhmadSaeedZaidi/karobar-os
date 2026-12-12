import { useThree } from '@react-three/fiber';
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { statusTone } from '../../components/ui';
import type { BoardFixture, RailFixture, ShelfFixture } from '../model/fixtures';
import { MAX_CRATES, MAX_NOTES } from '../model/fixtures';
import { STATION, slotAt } from '../model/layout';
import type { Station } from '../model/shop';
import { Box } from './Box';
import { geometries, materials, toneColor, toneMaterial } from './materials';
import { CRATE, crateSlot, laneY, NOTE, noteSlot, PARCEL, parcelSlot, STOCK_HEIGHT } from './places';
import { useDamped, useTweens } from './useMotion';

const matrix = new THREE.Matrix4();
const position = new THREE.Vector3();
const scale = new THREE.Vector3();
const IDENTITY = new THREE.Quaternion();
const ONE = new THREE.Vector3(1, 1, 1);

const STOCK = {
  width: CRATE.width - 2 * CRATE.wall - 0.012,
  depth: CRATE.depth - 2 * CRATE.wall - 0.012
};

/** How far above its lane a new parcel starts before it drops in. */
const DROP = 0.3;

const POSTS: Array<[number, number]> = [
  [-0.78, -0.28],
  [0.78, -0.28],
  [-0.78, 0.28],
  [0.78, 0.28]
];
const SHELF_BOARDS = [0.32, 1.0, 1.72];

interface FixtureProps<T> {
  stationKey: string;
  fixture: T;
  reducedMotion: boolean;
}

/** A steel shelf. Each crate is one record and the stock in it shows the quantity. */
function Shelf({ stationKey, fixture, reducedMotion }: FixtureProps<ShelfFixture>) {
  const crates = useRef<THREE.InstancedMesh>(null);
  const stock = useRef<THREE.InstancedMesh>(null);
  const ids = fixture.crates.map((crate) => crate.id);
  const targets = fixture.crates.map((crate, index) => [...crateSlot(index), crate.fill]);
  const start = fixture.crates.map((_, index) => [...crateSlot(index), 0]);

  const write = useCallback((values: number[][]) => {
    const crateMesh = crates.current;
    const stockMesh = stock.current;
    if (!crateMesh || !stockMesh) {
      return;
    }
    values.forEach(([x, y, z, fill], index) => {
      crateMesh.setMatrixAt(index, matrix.compose(position.set(x, y, z), IDENTITY, ONE));
      stockMesh.setMatrixAt(
        index,
        matrix.compose(
          position.set(x, y + CRATE.wall, z),
          IDENTITY,
          scale.set(STOCK.width, Math.max(fill, 0.01) * STOCK_HEIGHT, STOCK.depth)
        )
      );
    });
    crateMesh.instanceMatrix.needsUpdate = true;
    stockMesh.instanceMatrix.needsUpdate = true;
  }, []);

  useTweens(ids, targets, start, reducedMotion, 5, write);

  return (
    <group name={`shelf-${stationKey}`}>
      {POSTS.map(([x, z]) => (
        <Box key={`${x}:${z}`} position={[x, STATION.height / 2, z]} size={[0.04, STATION.height, 0.04]} material={materials.steel} cast />
      ))}
      {SHELF_BOARDS.map((y) => (
        <Box key={y} position={[0, y, 0]} size={[STATION.width, 0.03, STATION.depth]} material={materials.steel} cast receive />
      ))}
      <instancedMesh
        ref={crates}
        name={`shelf-crates-${stationKey}`}
        args={[geometries.crate, materials.jute, MAX_CRATES]}
        count={fixture.crates.length}
        frustumCulled={false}
        castShadow
        receiveShadow
      />
      <instancedMesh
        ref={stock}
        name={`shelf-stock-${stationKey}`}
        args={[geometries.block, materials.stock, MAX_CRATES]}
        count={fixture.crates.length}
        frustumCulled={false}
        castShadow
      />
    </group>
  );
}

/** A set of lanes, one for each status. Each parcel is a record and sits in the lane of its status. */
function Rail({ stationKey, fixture, reducedMotion }: FixtureProps<RailFixture>) {
  const parcels = useRef<THREE.InstancedMesh>(null);
  const lanes = fixture.lanes.length;

  const depthOf = useMemo(() => {
    const depth = new Map<string, number>();
    for (const parcel of fixture.parcels) {
      const used = depth.get(`${parcel.lane}`) ?? 0;
      depth.set(`${parcel.lane}`, used + 1);
      depth.set(parcel.id, used);
    }
    return depth;
  }, [fixture]);

  const ids = fixture.parcels.map((parcel) => parcel.id);
  const targets = fixture.parcels.map((parcel) => parcelSlot(parcel.lane, lanes, depthOf.get(parcel.id) ?? 0));
  // The parcels that are there on the first render stand in their lanes. A parcel that arrives
  // later drops in from above.
  const known = useRef<Set<string> | null>(null);
  const start =
    known.current === null
      ? null
      : ids.map((id, index) => {
          if (known.current?.has(id)) {
            return undefined;
          }
          const [x, y, z] = targets[index];
          return [x, y + DROP, z];
        });

  const write = useCallback((values: number[][]) => {
    const mesh = parcels.current;
    if (!mesh) {
      return;
    }
    values.forEach(([x, y, z], index) => {
      mesh.setMatrixAt(
        index,
        matrix.compose(position.set(x, y, z), IDENTITY, scale.set(PARCEL.width, PARCEL.height, PARCEL.depth))
      );
    });
    mesh.instanceMatrix.needsUpdate = true;
  }, []);

  useTweens(ids, targets, start, reducedMotion, 6, write);

  useLayoutEffect(() => {
    known.current = new Set(ids);
  }, [ids]);

  useLayoutEffect(() => {
    const mesh = parcels.current;
    if (!mesh) {
      return;
    }
    fixture.parcels.forEach((parcel, index) => {
      mesh.setColorAt(index, toneColor(statusTone(fixture.lanes[parcel.lane].status)));
    });
    if (mesh.instanceColor) {
      mesh.instanceColor.needsUpdate = true;
    }
  }, [fixture]);

  return (
    <group name={`rail-${stationKey}`}>
      <Box position={[0, 0.975, -0.27]} size={[STATION.width, 1.75, 0.03]} material={materials.board} receive />
      {fixture.lanes.map((lane, index) => (
        <group key={lane.status}>
          <Box
            position={[-0.62, laneY(index, lanes), -0.245]}
            size={[0.12, 0.12, 0.02]}
            material={toneMaterial(statusTone(lane.status))}
          />
          <Box
            position={[0.12, laneY(index, lanes) - PARCEL.height / 2 - 0.009, 0]}
            size={[1.2, 0.018, STATION.depth - 0.08]}
            material={materials.steel}
            cast
            receive
          />
        </group>
      ))}
      <instancedMesh
        ref={parcels}
        name={`rail-parcels-${stationKey}`}
        args={[geometries.box, materials.tinted, MAX_NOTES * 3]}
        count={fixture.parcels.length}
        frustumCulled={false}
        castShadow
      />
    </group>
  );
}

/** A pin board. Each note is the most recent record. */
function Board({ stationKey, fixture, reducedMotion }: FixtureProps<BoardFixture>) {
  const notes = useRef<THREE.InstancedMesh>(null);
  const ids = fixture.notes.map((note) => note.id);
  const targets = fixture.notes.map((_, index) => [...noteSlot(index), 1]);
  const start = fixture.notes.map((_, index) => [...noteSlot(index), 0]);

  const write = useCallback((values: number[][]) => {
    const mesh = notes.current;
    if (!mesh) {
      return;
    }
    values.forEach(([x, y, z, presence], index) => {
      const size = Math.max(presence, 0.01);
      mesh.setMatrixAt(
        index,
        matrix.compose(position.set(x, y, z), IDENTITY, scale.set(NOTE.width * size, NOTE.height * size, NOTE.depth))
      );
    });
    mesh.instanceMatrix.needsUpdate = true;
  }, []);

  useTweens(ids, targets, start, reducedMotion, 7, write);

  useLayoutEffect(() => {
    const mesh = notes.current;
    if (!mesh) {
      return;
    }
    fixture.notes.forEach((note, index) => {
      mesh.setColorAt(index, toneColor(statusTone(note.status)));
    });
    if (mesh.instanceColor) {
      mesh.instanceColor.needsUpdate = true;
    }
  }, [fixture]);

  return (
    <group name={`board-${stationKey}`}>
      <Box position={[0, 1.32, -0.27]} size={[STATION.width - 0.08, 1.3, 0.03]} material={materials.cork} receive />
      <Box position={[-0.78, 1.32, -0.27]} size={[0.04, 1.38, 0.05]} material={materials.woodDark} />
      <Box position={[0.78, 1.32, -0.27]} size={[0.04, 1.38, 0.05]} material={materials.woodDark} />
      <instancedMesh
        ref={notes}
        name={`board-notes-${stationKey}`}
        args={[geometries.box, materials.tinted, MAX_NOTES]}
        count={fixture.notes.length}
        frustumCulled={false}
        castShadow
      />
    </group>
  );
}

export interface StationViewProps {
  station: Station;
  reducedMotion: boolean;
  active: boolean;
  onSelect?: (target: string) => void;
}

/** One module of the shop, standing in its slot. */
export function StationView({ station, reducedMotion, active, onSelect }: StationViewProps) {
  const slot = slotAt(station.slot);
  const group = useRef<THREE.Group>(null);
  const [hovered, setHovered] = useState(false);
  const invalidate = useThree((state3d) => state3d.invalidate);

  const applyPresence = useCallback((value: number) => group.current?.scale.setScalar(value), []);
  useDamped(1, 4, reducedMotion, applyPresence, 0);

  useEffect(() => {
    document.body.style.cursor = hovered ? 'pointer' : '';
    return () => {
      document.body.style.cursor = '';
    };
  }, [hovered]);

  useLayoutEffect(() => {
    invalidate();
  }, [active, hovered, invalidate]);

  const select = useCallback(() => onSelect?.(station.key), [onSelect, station.key]);
  const enter = useCallback(() => setHovered(true), []);
  const leave = useCallback(() => setHovered(false), []);

  return (
    <group ref={group} name={`station-group-${station.key}`} position={[slot.x, 0, slot.z]} rotation={[0, slot.rotationY, 0]}>
      {station.fixture.kind === 'shelf' && (
        <Shelf stationKey={station.key} fixture={station.fixture} reducedMotion={reducedMotion} />
      )}
      {station.fixture.kind === 'rail' && (
        <Rail stationKey={station.key} fixture={station.fixture} reducedMotion={reducedMotion} />
      )}
      {station.fixture.kind === 'board' && (
        <Board stationKey={station.key} fixture={station.fixture} reducedMotion={reducedMotion} />
      )}
      <mesh
        name={`station-${station.key}`}
        geometry={geometries.box}
        material={materials.hit}
        position={[0, STATION.height / 2, 0]}
        scale={[STATION.width, STATION.height, STATION.depth]}
        visible={false}
        onClick={select}
        onPointerOver={enter}
        onPointerOut={leave}
      />
      <mesh
        name={`station-highlight-${station.key}`}
        geometry={geometries.box}
        material={materials.highlight}
        position={[0, 0.012, 0]}
        scale={[STATION.width + 0.16, 0.024, STATION.depth + 0.16]}
        visible={active || hovered}
      />
    </group>
  );
}
