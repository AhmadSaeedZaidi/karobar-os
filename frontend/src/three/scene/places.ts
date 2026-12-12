import { BELL, COUNTER, PHONE } from '../model/layout';

/** Height of the stock block inside a crate when the crate is full. */
export const STOCK_HEIGHT = 0.34;

export const CRATE = { width: 0.32, depth: 0.42, height: 0.2, wall: 0.018 };
export const PARCEL = { width: 0.24, height: 0.16, depth: 0.34 };
export const NOTE = { width: 0.3, height: 0.22, depth: 0.012 };
export const SLIP = { width: 0.34, height: 0.004, depth: 0.42 };

/** Top of the two shelf boards that carry crates. */
const SHELF_TOPS = [0.335, 1.015];
const CRATE_PITCH = 0.36;
const FRONT = 0.02;

/** Where crate `index` sits on its shelf, in the coordinates of the station. */
export function crateSlot(index: number): [number, number, number] {
  return [((index % 4) - 1.5) * CRATE_PITCH, SHELF_TOPS[Math.floor(index / 4)], FRONT];
}

const LANE_TOP = 1.8;
const LANE_BOTTOM = 0.2;

/** Height of the centre of a lane. The first status is the top lane. */
export function laneY(lane: number, lanes: number): number {
  const height = (LANE_TOP - LANE_BOTTOM) / lanes;
  return LANE_TOP - height * (lane + 0.5);
}

const PARCEL_PITCH = 0.3;

/** Where a parcel sits in its lane. `depth` counts from the front of the lane. */
export function parcelSlot(lane: number, lanes: number, depth: number): [number, number, number] {
  return [-0.12 + depth * PARCEL_PITCH, laneY(lane, lanes), FRONT + 0.01];
}

/** Where note `index` is pinned on its board. */
export function noteSlot(index: number): [number, number, number] {
  return [((index % 3) - 1) * 0.46, 1.62 - Math.floor(index / 3) * 0.42, -0.245];
}

/** The spike on the counter that holds the pending approval slips. */
export const SPIKE = { x: (PHONE.x + BELL.x) / 2, z: COUNTER.z };

export function slipY(index: number): number {
  return COUNTER.height + 0.02 + index * 0.014;
}
