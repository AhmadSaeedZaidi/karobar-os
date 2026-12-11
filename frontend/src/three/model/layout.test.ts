import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import {
  BELL,
  MAX_STATIONS,
  PHONE,
  RAIL,
  ROOM,
  STATION,
  fitDistance,
  placeCamera,
  pointOnRail,
  railLength,
  railParam,
  slotAt,
  stationFront,
  visibleWindow
} from './layout';

function projectedBounds(view: { width: number; height: number; insetRight: number; insetBottom: number }) {
  const camera = new THREE.PerspectiveCamera();
  placeCamera(camera, view);
  const point = new THREE.Vector3();
  const bounds = { minX: Infinity, maxX: -Infinity, minY: Infinity, maxY: -Infinity };
  for (const x of [0, ROOM.width]) {
    for (const y of [0, ROOM.height]) {
      for (const z of [0, ROOM.depth]) {
        point.set(x, y, z).project(camera);
        bounds.minX = Math.min(bounds.minX, point.x);
        bounds.maxX = Math.max(bounds.maxX, point.x);
        bounds.minY = Math.min(bounds.minY, point.y);
        bounds.maxY = Math.max(bounds.maxY, point.y);
      }
    }
  }
  return bounds;
}

describe('slotAt', () => {
  it('places three stations along the back wall and two along the left wall', () => {
    const slots = Array.from({ length: MAX_STATIONS }, (_, index) => slotAt(index));
    expect(slots.slice(0, 3).every((slot) => slot.rotationY === 0)).toBe(true);
    expect(slots.slice(0, 3).map((slot) => slot.z)).toEqual([slots[0].z, slots[0].z, slots[0].z]);
    expect(slots[0].x).toBeLessThan(slots[1].x);
    expect(slots[1].x).toBeLessThan(slots[2].x);
    expect(slots.slice(3).every((slot) => slot.rotationY === Math.PI / 2)).toBe(true);
    expect(slots[3].x).toBe(slots[4].x);
    expect(slots[3].z).toBeLessThan(slots[4].z);
  });

  it('keeps every station inside the room', () => {
    for (let index = 0; index < MAX_STATIONS; index += 1) {
      const slot = slotAt(index);
      const alongX = slot.rotationY === 0;
      const half = STATION.width / 2;
      const minX = slot.x - (alongX ? half : STATION.depth / 2);
      const maxX = slot.x + (alongX ? half : STATION.depth / 2);
      const minZ = slot.z - (alongX ? STATION.depth / 2 : half);
      const maxZ = slot.z + (alongX ? STATION.depth / 2 : half);
      expect(minX).toBeGreaterThanOrEqual(0);
      expect(maxX).toBeLessThanOrEqual(ROOM.width);
      expect(minZ).toBeGreaterThanOrEqual(0);
      expect(maxZ).toBeLessThanOrEqual(ROOM.depth);
    }
  });

  it('has no slot beyond the fifth station', () => {
    expect(() => slotAt(MAX_STATIONS)).toThrow();
  });
});

describe('lantern rail', () => {
  it('wraps at the end of the loop', () => {
    const [x, z] = pointOnRail(railLength());
    expect(x).toBeCloseTo(pointOnRail(0)[0], 6);
    expect(z).toBeCloseTo(pointOnRail(0)[1], 6);
  });

  it('finds the closest point on the rail', () => {
    const cases: Array<[number, number, number, number]> = [
      [3, 0.4, 3, RAIL.z0],
      [0.4, 2, RAIL.x0, 2],
      [5, 5, 5, RAIL.z1],
      [7, 2, RAIL.x1, 2]
    ];
    for (const [x, z, railX, railZ] of cases) {
      const [px, pz] = pointOnRail(railParam(x, z));
      expect(px).toBeCloseTo(railX, 6);
      expect(pz).toBeCloseTo(railZ, 6);
    }
  });

  it('stops a station in front of its fixture', () => {
    for (let index = 0; index < MAX_STATIONS; index += 1) {
      const slot = slotAt(index);
      const [frontX, frontZ] = stationFront(slot);
      const [px, pz] = pointOnRail(railParam(frontX, frontZ));
      const [frontStopX, frontStopZ] = pointOnRail(railParam(px, pz));
      expect(frontStopX).toBeCloseTo(px, 6);
      expect(frontStopZ).toBeCloseTo(pz, 6);
      if (slot.rotationY === 0) {
        expect(px).toBeCloseTo(slot.x, 6);
        expect(pz).toBeCloseTo(RAIL.z0, 6);
      } else {
        expect(pz).toBeCloseTo(slot.z, 6);
        expect(px).toBeGreaterThan(slot.x);
        expect(px).toBeLessThanOrEqual(RAIL.x0 + 0.2);
      }
    }
  });

  it('stops over the phone and the bell on the counter', () => {
    const [phoneX, phoneZ] = pointOnRail(railParam(PHONE.x, PHONE.z));
    expect(phoneX).toBeCloseTo(PHONE.x, 6);
    expect(phoneZ).toBeCloseTo(RAIL.z1, 6);
    const [bellX, bellZ] = pointOnRail(railParam(BELL.x, BELL.z));
    expect(bellX).toBeCloseTo(BELL.x, 6);
    expect(bellZ).toBeCloseTo(RAIL.z1, 6);
  });
});

describe('camera', () => {
  const phone = { width: 390, height: 330, insetRight: 0, insetBottom: 0 };
  const docked = { width: 1280, height: 800, insetRight: 448, insetBottom: 0 };
  const sheet = { width: 390, height: 800, insetRight: 0, insetBottom: 480 };

  it('fits the whole room in a phone viewport', () => {
    const bounds = projectedBounds(phone);
    expect(bounds.minX).toBeGreaterThanOrEqual(-1);
    expect(bounds.maxX).toBeLessThanOrEqual(1);
    expect(bounds.minY).toBeGreaterThanOrEqual(-1);
    expect(bounds.maxY).toBeLessThanOrEqual(1);
  });

  it('keeps the room clear of a docked panel and a bottom sheet', () => {
    const dockedBounds = projectedBounds(docked);
    expect(dockedBounds.maxX).toBeLessThanOrEqual(1 - (2 * docked.insetRight) / docked.width);
    expect(dockedBounds.minX).toBeGreaterThanOrEqual(-1);

    const sheetBounds = projectedBounds(sheet);
    expect(sheetBounds.minY).toBeGreaterThanOrEqual(-1 + (2 * sheet.insetBottom) / sheet.height);
    expect(sheetBounds.maxY).toBeLessThanOrEqual(1);
  });

  it('shifts the room into the uncovered area instead of shrinking it', () => {
    const plain = { width: docked.width - docked.insetRight, height: docked.height, insetRight: 0, insetBottom: 0 };
    expect(fitDistance(docked)).toBeCloseTo(fitDistance(plain), 1);

    const bounds = projectedBounds(docked);
    const window = visibleWindow(docked);
    expect((bounds.minX + bounds.maxX) / 2).toBeCloseTo(window.centerX, 2);
    expect((bounds.minY + bounds.maxY) / 2).toBeCloseTo(window.centerY, 2);
  });

  it('looks into the room from the open front-right corner', () => {
    const camera = new THREE.PerspectiveCamera();
    placeCamera(camera, phone);
    expect(camera.position.x).toBeGreaterThan(ROOM.width / 2);
    expect(camera.position.z).toBeGreaterThan(ROOM.depth / 2);
    expect(camera.position.y).toBeGreaterThan(ROOM.height);
  });
});
