import { useThree } from '@react-three/fiber';
import { useLayoutEffect, useMemo } from 'react';
import * as THREE from 'three';
import type { CameraView } from '../model/layout';
import { placeCamera } from '../model/layout';
import type { ShopModel } from '../model/shop';
import { CounterView } from './Counter';
import type { ActiveCue } from './cue';
import { LanternView } from './Lantern';
import { Room } from './Room';
import { StationView } from './Station';

export type { ActiveCue } from './cue';

export interface ShopWorldProps {
  model: ShopModel;
  cue: ActiveCue | null;
  reducedMotion: boolean;
  onSelect?: (target: string) => void;
  active?: string | null;
  view?: CameraView;
}

/** Fits the camera to the part of the canvas that the page leaves free. */
function CameraRig({ view }: { view?: CameraView }) {
  const camera = useThree((state3d) => state3d.camera) as THREE.PerspectiveCamera;
  const size = useThree((state3d) => state3d.size);
  const invalidate = useThree((state3d) => state3d.invalidate);
  const insetRight = view?.insetRight ?? 0;
  const insetBottom = view?.insetBottom ?? 0;

  useLayoutEffect(() => {
    if (size.width < 2 || size.height < 2) {
      return;
    }
    placeCamera(camera, { width: size.width, height: size.height, insetRight, insetBottom });
    camera.updateProjectionMatrix();
    invalidate();
  }, [camera, size.width, size.height, insetRight, insetBottom, invalidate]);

  return null;
}

/** The one light that casts shadows. */
function Sun() {
  const sun = useMemo(() => {
    const light = new THREE.DirectionalLight('#fff4e0', 2.4);
    light.position.set(7.6, 8, 7.8);
    light.target.position.set(3.4, 0.8, 1.8);
    light.castShadow = true;
    light.shadow.mapSize.set(1024, 1024);
    light.shadow.camera.left = -5.5;
    light.shadow.camera.right = 5.5;
    light.shadow.camera.top = 5.5;
    light.shadow.camera.bottom = -5.5;
    light.shadow.camera.near = 1;
    light.shadow.camera.far = 22;
    light.shadow.bias = -0.0005;
    light.shadow.normalBias = 0.03;
    return light;
  }, []);

  return (
    <>
      <primitive object={sun} />
      <primitive object={sun.target} />
    </>
  );
}

/** The whole shop, without the canvas. */
export function ShopWorld({ model, cue, reducedMotion, onSelect, active = null, view }: ShopWorldProps) {
  return (
    <group dispose={null}>
      <CameraRig view={view} />
      <hemisphereLight args={['#fffaf0', '#b9a98f', 0.9]} />
      <Sun />
      <Room />
      {model.stations.map((station) => (
        <StationView
          key={station.key}
          station={station}
          reducedMotion={reducedMotion}
          active={active === station.key}
          onSelect={onSelect}
        />
      ))}
      <CounterView model={model} cue={cue} reducedMotion={reducedMotion} onSelect={onSelect} />
      <LanternView model={model} cue={cue} reducedMotion={reducedMotion} />
    </group>
  );
}
