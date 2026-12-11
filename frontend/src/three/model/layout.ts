import * as THREE from 'three';
import { wrap } from './motion';

/** Interior size of the shop in metres. The floor spans x 0..width and z 0..depth. */
export const ROOM = { width: 7.2, depth: 5.6, height: 3.3 } as const;
export const STATION = { width: 1.6, depth: 0.6, height: 2.0 } as const;
export const MAX_STATIONS = 5;

/** The rectangular ceiling rail the lantern travels on. */
export const RAIL = { x0: 1.15, x1: 5.95, z0: 1.3, z1: 3.45, y: 3.0 } as const;
export const LANTERN_HOME = { x: 3.55, z: RAIL.z0 } as const;

export const COUNTER = { x: 4.7, z: RAIL.z1, width: 2.2, depth: 0.8, height: 0.92 } as const;
export const PHONE = { x: 4.1, z: RAIL.z1 } as const;
export const BELL = { x: 5.3, z: RAIL.z1 } as const;

export interface Slot {
  x: number;
  z: number;
  rotationY: number;
}

/** Where the station with the given index stands: three along the back wall, two along the left wall. */
export function slotAt(index: number): Slot {
  if (index < 0 || index >= MAX_STATIONS) {
    throw new RangeError(`No station slot at index ${index}`);
  }
  if (index < 3) {
    return { x: 1.5 + index * 2.1, z: 0.42, rotationY: 0 };
  }
  return { x: 0.42, z: 1.7 + (index - 3) * 1.75, rotationY: Math.PI / 2 };
}

/** The floor point in front of a station, where the lantern stops. */
export function stationFront(slot: Slot): [number, number] {
  return [slot.x + Math.sin(slot.rotationY) * 0.9, slot.z + Math.cos(slot.rotationY) * 0.9];
}

const ALONG = RAIL.x1 - RAIL.x0;
const ACROSS = RAIL.z1 - RAIL.z0;

export function railLength(): number {
  return 2 * ALONG + 2 * ACROSS;
}

/** The point on the rail at distance `s` from the back-left corner, measured clockwise from above. */
export function pointOnRail(s: number): [number, number] {
  let d = wrap(s, railLength());
  if (d < ALONG) {
    return [RAIL.x0 + d, RAIL.z0];
  }
  d -= ALONG;
  if (d < ACROSS) {
    return [RAIL.x1, RAIL.z0 + d];
  }
  d -= ACROSS;
  if (d < ALONG) {
    return [RAIL.x1 - d, RAIL.z1];
  }
  d -= ALONG;
  return [RAIL.x0, RAIL.z1 - d];
}

function clamp(value: number, low: number, high: number): number {
  return Math.min(high, Math.max(low, value));
}

/** The rail distance of the point on the rail closest to a floor position. */
export function railParam(x: number, z: number): number {
  const nearX = clamp(x, RAIL.x0, RAIL.x1);
  const nearZ = clamp(z, RAIL.z0, RAIL.z1);
  const candidates: Array<[number, number, number]> = [
    [nearX - RAIL.x0, nearX, RAIL.z0],
    [ALONG + nearZ - RAIL.z0, RAIL.x1, nearZ],
    [ALONG + ACROSS + RAIL.x1 - nearX, nearX, RAIL.z1],
    [2 * ALONG + ACROSS + RAIL.z1 - nearZ, RAIL.x0, nearZ]
  ];
  let best = candidates[0];
  let bestDistance = Infinity;
  for (const candidate of candidates) {
    const distance = (candidate[1] - x) ** 2 + (candidate[2] - z) ** 2;
    if (distance < bestDistance) {
      best = candidate;
      bestDistance = distance;
    }
  }
  return best[0];
}

export const CAMERA_FOV = 32;
const AZIMUTH = THREE.MathUtils.degToRad(40);
const ELEVATION = THREE.MathUtils.degToRad(30);
const MARGIN = 0.97;
const MAX_NDC_ERROR = 1e-4;

/** Canvas size in CSS pixels and the part of it covered by a panel on the right or a sheet at the bottom. */
export interface CameraView {
  width: number;
  height: number;
  insetRight: number;
  insetBottom: number;
}

/** The part of the canvas that is not covered, in normalised device coordinates. */
export function visibleWindow(view: CameraView) {
  return {
    centerX: -view.insetRight / view.width,
    centerY: view.insetBottom / view.height,
    halfWidth: 1 - view.insetRight / view.width,
    halfHeight: 1 - view.insetBottom / view.height
  };
}

const direction = new THREE.Vector3(
  Math.sin(AZIMUTH) * Math.cos(ELEVATION),
  Math.sin(ELEVATION),
  Math.cos(AZIMUTH) * Math.cos(ELEVATION)
);
const corners: Array<[number, number, number]> = [];
for (const x of [0, ROOM.width]) {
  for (const y of [0, ROOM.height]) {
    for (const z of [0, ROOM.depth]) {
      corners.push([x, y, z]);
    }
  }
}
const scratch = new THREE.PerspectiveCamera();
const probe = new THREE.Vector3();
const right = new THREE.Vector3();
const up = new THREE.Vector3();

function aim(camera: THREE.PerspectiveCamera, target: THREE.Vector3, distance: number, view: CameraView): void {
  camera.fov = CAMERA_FOV;
  camera.aspect = view.width / view.height;
  if (view.insetRight > 0 || view.insetBottom > 0) {
    camera.setViewOffset(view.width, view.height, view.insetRight / 2, view.insetBottom / 2, view.width, view.height);
  } else {
    camera.clearViewOffset();
  }
  camera.position.copy(direction).multiplyScalar(distance).add(target);
  camera.lookAt(target);
  camera.updateMatrixWorld();
}

const bounds = { minX: 0, maxX: 0, minY: 0, maxY: 0 };

function measure(): void {
  bounds.minX = Infinity;
  bounds.maxX = -Infinity;
  bounds.minY = Infinity;
  bounds.maxY = -Infinity;
  for (const [x, y, z] of corners) {
    probe.set(x, y, z).project(scratch);
    bounds.minX = Math.min(bounds.minX, probe.x);
    bounds.maxX = Math.max(bounds.maxX, probe.x);
    bounds.minY = Math.min(bounds.minY, probe.y);
    bounds.maxY = Math.max(bounds.maxY, probe.y);
  }
}

function fits(target: THREE.Vector3, distance: number, view: CameraView): boolean {
  aim(scratch, target, distance, view);
  const window = visibleWindow(view);
  for (const [x, y, z] of corners) {
    probe.set(x, y, z).project(scratch);
    if (
      Math.abs(probe.x - window.centerX) > window.halfWidth * MARGIN ||
      Math.abs(probe.y - window.centerY) > window.halfHeight * MARGIN
    ) {
      return false;
    }
  }
  return true;
}

function solveDistance(target: THREE.Vector3, view: CameraView): number {
  let near = 2;
  let far = 120;
  for (let pass = 0; pass < 40; pass += 1) {
    const middle = (near + far) / 2;
    if (fits(target, middle, view)) {
      far = middle;
    } else {
      near = middle;
    }
  }
  return far;
}

/** The point the camera looks at so that the room sits centred in the uncovered part of the canvas. */
function solveTarget(view: CameraView): THREE.Vector3 {
  const target = new THREE.Vector3(ROOM.width / 2, ROOM.height * 0.45, ROOM.depth / 2);
  const window = visibleWindow(view);
  const tangent = Math.tan(THREE.MathUtils.degToRad(CAMERA_FOV / 2));
  for (let pass = 0; pass < 8; pass += 1) {
    const distance = solveDistance(target, view);
    aim(scratch, target, distance, view);
    measure();
    const shiftX = (bounds.minX + bounds.maxX) / 2 - window.centerX;
    const shiftY = (bounds.minY + bounds.maxY) / 2 - window.centerY;
    if (Math.abs(shiftX) < MAX_NDC_ERROR && Math.abs(shiftY) < MAX_NDC_ERROR) {
      break;
    }
    right.setFromMatrixColumn(scratch.matrixWorld, 0);
    up.setFromMatrixColumn(scratch.matrixWorld, 1);
    target.addScaledVector(right, shiftX * distance * tangent * scratch.aspect);
    target.addScaledVector(up, shiftY * distance * tangent);
  }
  return target;
}

/** The camera distance at which the whole room fits in the uncovered part of the canvas. */
export function fitDistance(view: CameraView): number {
  return solveDistance(solveTarget(view), view);
}

/** Positions the camera so that the whole room fits in the uncovered part of the canvas. */
export function placeCamera(camera: THREE.PerspectiveCamera, view: CameraView): void {
  const target = solveTarget(view);
  aim(camera, target, solveDistance(target, view), view);
}

/** Projects a world point to CSS pixels on the canvas. */
export function projectToCanvas(
  camera: THREE.Camera,
  point: [number, number, number],
  view: CameraView
): { x: number; y: number } {
  probe.set(point[0], point[1], point[2]).project(camera);
  return { x: ((probe.x + 1) / 2) * view.width, y: ((1 - probe.y) / 2) * view.height };
}
