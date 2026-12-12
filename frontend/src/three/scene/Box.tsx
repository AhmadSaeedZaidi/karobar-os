import type * as THREE from 'three';
import { geometries } from './materials';

interface BoxProps {
  position: [number, number, number];
  size: [number, number, number];
  material: THREE.Material;
  cast?: boolean;
  receive?: boolean;
}

/** A box of the given size, drawn with the shared unit geometry. */
export function Box({ position, size, material, cast = false, receive = false }: BoxProps) {
  return (
    <mesh
      geometry={geometries.box}
      material={material}
      position={position}
      scale={size}
      castShadow={cast}
      receiveShadow={receive}
    />
  );
}
