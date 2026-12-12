import { RAIL, ROOM } from '../model/layout';
import { Box } from './Box';
import { materials } from './materials';

const RAIL_POSTS: Array<[number, number]> = [
  [RAIL.x0, RAIL.z0],
  [RAIL.x1, RAIL.z0],
  [RAIL.x0, RAIL.z1],
  [RAIL.x1, RAIL.z1]
];

/** The floor, the two walls that are in view, and the green band along the bottom of the walls. */
export function Room() {
  const { width, depth, height } = ROOM;
  return (
    <group name="room">
      <Box position={[width / 2, -0.05, depth / 2]} size={[width + 0.2, 0.1, depth + 0.2]} material={materials.floor} receive />
      <Box position={[width / 2, height / 2, -0.05]} size={[width + 0.2, height, 0.1]} material={materials.wall} receive />
      <Box position={[-0.05, height / 2, depth / 2]} size={[0.1, height, depth]} material={materials.wall} receive />
      <Box position={[width / 2, 0.5, 0.006]} size={[width, 1, 0.012]} material={materials.dado} receive />
      <Box position={[0.006, 0.5, depth / 2]} size={[0.012, 1, depth]} material={materials.dado} receive />
      <Box position={[width / 2, 1.03, 0.014]} size={[width, 0.06, 0.012]} material={materials.dadoCap} />
      <Box position={[0.014, 1.03, depth / 2]} size={[0.012, 0.06, depth]} material={materials.dadoCap} />
      <CeilingRail />
    </group>
  );
}

/** The rectangular rail the lantern hangs from. */
function CeilingRail() {
  const along = RAIL.x1 - RAIL.x0;
  const across = RAIL.z1 - RAIL.z0;
  const midX = (RAIL.x0 + RAIL.x1) / 2;
  const midZ = (RAIL.z0 + RAIL.z1) / 2;
  const barY = RAIL.y + 0.03;
  const drop = ROOM.height - barY;
  return (
    <group name="ceiling-rail">
      <Box position={[midX, barY, RAIL.z0]} size={[along + 0.04, 0.035, 0.035]} material={materials.steelDark} cast />
      <Box position={[midX, barY, RAIL.z1]} size={[along + 0.04, 0.035, 0.035]} material={materials.steelDark} cast />
      <Box position={[RAIL.x0, barY, midZ]} size={[0.035, 0.035, across + 0.04]} material={materials.steelDark} cast />
      <Box position={[RAIL.x1, barY, midZ]} size={[0.035, 0.035, across + 0.04]} material={materials.steelDark} cast />
      {RAIL_POSTS.map(([x, z]) => (
        <Box key={`${x}:${z}`} position={[x, barY + drop / 2, z]} size={[0.016, drop, 0.016]} material={materials.steelDark} />
      ))}
    </group>
  );
}
