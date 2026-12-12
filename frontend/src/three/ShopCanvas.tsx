import { Canvas } from '@react-three/fiber';
import { useLayoutEffect, useMemo, useRef, useState, type RefObject } from 'react';
import * as THREE from 'three';
import { useReducedMotion } from '../lib/useReducedMotion';
import { CAMERA_FOV, placeCamera, projectToCanvas } from './model/layout';
import { shopLabels, spreadLabels } from './model/labels';
import type { ActiveCue } from './model/queue';
import type { ShopModel } from './model/shop';
import { ShopWorld } from './scene/ShopWorld';

export interface ShopCanvasProps {
  model: ShopModel;
  cue: ActiveCue | null;
  active?: string | null;
  onSelect?: (target: string) => void;
  className?: string;
}

function useElementSize(ref: RefObject<HTMLElement>) {
  const [size, setSize] = useState({ width: 0, height: 0 });
  useLayoutEffect(() => {
    const element = ref.current;
    if (!element) {
      return;
    }
    const measure = () => setSize({ width: element.clientWidth, height: element.clientHeight });
    measure();
    if (typeof ResizeObserver === 'undefined') {
      return;
    }
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => observer.disconnect();
  }, [ref]);
  return size;
}

/** The shop scene with a plain button over each thing that can be opened. */
export default function ShopCanvas({ model, cue, active = null, onSelect, className }: ShopCanvasProps) {
  const reducedMotion = useReducedMotion();
  const host = useRef<HTMLDivElement | null>(null);
  const size = useElementSize(host);
  const camera = useMemo(() => new THREE.PerspectiveCamera(), []);
  const labels = useMemo(() => shopLabels(model), [model]);

  const placed = useMemo(() => {
    if (size.width < 2 || size.height < 2) {
      return [];
    }
    const view = { width: size.width, height: size.height };
    camera.aspect = view.width / view.height;
    placeCamera(camera, view);
    camera.updateProjectionMatrix();
    const boxes = labels.map((label) => {
      const at = projectToCanvas(camera, label.point, view);
      return {
        x: at.x,
        y: at.y,
        width: Math.min(size.width * 0.42, Math.max(72, label.title.length * 6.4 + 16)),
        height: size.width >= 640 ? 38 : 24
      };
    });
    const spread = spreadLabels(boxes, view.height);
    return labels.map((label, index) => ({ ...label, at: spread[index] }));
  }, [camera, labels, size.width, size.height]);

  return (
    <div ref={host} className={className ?? 'absolute inset-0'}>
      <Canvas
        frameloop="demand"
        dpr={[1, 2]}
        shadows="percentage"
        gl={{ antialias: true, powerPreference: 'low-power' }}
        camera={{ fov: CAMERA_FOV, near: 0.1, far: 100 }}
      >
        <ShopWorld
          model={model}
          cue={cue}
          reducedMotion={reducedMotion}
          active={active}
          onSelect={onSelect}
        />
      </Canvas>

      <div className="pointer-events-none absolute inset-0">
        {placed.map((label) => (
          <button
            key={label.key}
            type="button"
            onClick={() => onSelect?.(label.key)}
            style={{
              left: label.at.x,
              top: label.at.y,
              transform: 'translate(-50%, -100%)'
            }}
            className={
              'pointer-events-auto absolute max-w-[10.5rem] rounded-md border bg-white/85 px-1.5 py-0.5 text-left shadow-sm backdrop-blur-sm transition hover:bg-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500 sm:py-1 ' +
              (active === label.key
                ? 'border-emerald-500 ring-2 ring-emerald-400/60'
                : 'border-slate-900/10')
            }
          >
            <span className="block truncate text-[10px] font-semibold leading-tight text-slate-800 sm:text-[11px]">
              {label.title}
            </span>
            <span className="tabular mt-0.5 hidden text-[10px] leading-tight text-slate-500 sm:block">
              {label.detail}
            </span>
          </button>
        ))}
      </div>
    </div>
  );
}
