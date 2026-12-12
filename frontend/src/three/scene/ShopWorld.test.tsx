import ReactThreeTestRenderer from '@react-three/test-renderer';
import type { ReactThreeTest } from '@react-three/test-renderer';
import * as THREE from 'three';
import { describe, expect, it, vi } from 'vitest';
import { inventoryModule, makeRecord, ordersModule } from '../../test/factories';
import { BELL, LANTERN_HOME, PHONE, pointOnRail, railParam, slotAt, stationFront } from '../model/layout';
import { buildShopModel } from '../model/shop';
import { parcelSlot, STOCK_HEIGHT } from './places';
import { ShopWorld, ShopWorldProps } from './ShopWorld';

const DT = 1 / 60;
const AMBER = 0xf59e0b;
const WARM = 0xffc46b;

type Renderer = ReactThreeTest.Renderer;
type Instance = ReactThreeTest.ReactThreeTestInstance;

function inventory() {
  return [
    makeRecord('r1', 'inventory', { name: 'Basmati', qty: 40 }),
    makeRecord('r2', 'inventory', { name: 'Oil', qty: 10 }),
  ];
}

function orders(status: string) {
  return [makeRecord('o1', 'orders', { order_no: 'K-1', customer_name: 'Ali' }, status)];
}

function props(overrides: Partial<ShopWorldProps> = {}): ShopWorldProps {
  return {
    model: buildShopModel({
      modules: [inventoryModule(), ordersModule()],
      records: { inventory: inventory(), orders: orders('new') },
      channel: { phone_number: '+923001234567', status: 'connected' },
      conversations: 3,
      pendingApprovals: 2,
    }),
    cue: null,
    reducedMotion: false,
    ...overrides,
  };
}

async function mount(overrides: Partial<ShopWorldProps> = {}): Promise<Renderer> {
  const renderer = await ReactThreeTestRenderer.create(<ShopWorld {...props(overrides)} />);
  await renderer.advanceFrames(1, DT);
  return renderer;
}

function object(node: Instance): THREE.Object3D {
  return node.instance as THREE.Object3D;
}

function instanced(node: Instance): THREE.InstancedMesh {
  return node.instance as THREE.InstancedMesh;
}

function matrixAt(mesh: THREE.InstancedMesh, index: number): number[] {
  return Array.from(mesh.instanceMatrix.array.slice(index * 16, index * 16 + 16));
}

describe('ShopWorld shelf', () => {
  it('draws one crate and one stock block for each displayed record', async () => {
    const renderer = await mount();
    const crates = instanced(renderer.scene.findByProps({ name: 'shelf-crates-inventory' }));
    const stock = instanced(renderer.scene.findByProps({ name: 'shelf-stock-inventory' }));
    expect(crates.count).toBe(2);
    expect(stock.count).toBe(2);
    await renderer.unmount();
  });

  it('fills the stock block of the fullest crate to the full height', async () => {
    const renderer = await mount();
    await renderer.advanceFrames(240, DT);
    const stock = instanced(renderer.scene.findByProps({ name: 'shelf-stock-inventory' }));
    expect(matrixAt(stock, 0)[5]).toBeCloseTo(STOCK_HEIGHT, 3);
    expect(matrixAt(stock, 1)[5]).toBeCloseTo(STOCK_HEIGHT * 0.25, 3);
    await renderer.unmount();
  });
});

describe('ShopWorld status rail', () => {
  it('moves a parcel to the lane of its new status', async () => {
    const renderer = await mount();
    const parcels = instanced(renderer.scene.findByProps({ name: 'rail-parcels-orders' }));
    const lanes = 6;
    const before = parcelSlot(0, lanes, 0);
    expect(matrixAt(parcels, 0)[12]).toBeCloseTo(before[0], 3);
    expect(matrixAt(parcels, 0)[13]).toBeCloseTo(before[1], 3);

    const model = buildShopModel({
      modules: [inventoryModule(), ordersModule()],
      records: { inventory: inventory(), orders: orders('packed') },
      channel: null,
      conversations: 0,
      pendingApprovals: 0,
    });
    await renderer.update(<ShopWorld {...props({ model })} />);
    await renderer.advanceFrames(240, DT);

    const after = parcelSlot(3, lanes, 0);
    expect(matrixAt(parcels, 0)[12]).toBeCloseTo(after[0], 3);
    expect(matrixAt(parcels, 0)[13]).toBeCloseTo(after[1], 3);
    await renderer.unmount();
  });
});

describe('ShopWorld lantern', () => {
  it('goes to the station named by a visit cue and back home when the cue ends', async () => {
    const renderer = await mount({ cue: { id: 1, cue: { kind: 'visit', target: 'inventory' } } });
    await renderer.advanceFrames(600, DT);
    const lantern = object(renderer.scene.findByProps({ name: 'lantern' }));
    const stop = pointOnRail(railParam(...stationFront(slotAt(0))));
    expect(lantern.position.x).toBeCloseTo(stop[0], 2);
    expect(lantern.position.z).toBeCloseTo(stop[1], 2);

    await renderer.update(<ShopWorld {...props()} />);
    await renderer.advanceFrames(600, DT);
    expect(lantern.position.x).toBeCloseTo(LANTERN_HOME.x, 2);
    expect(lantern.position.z).toBeCloseTo(LANTERN_HOME.z, 2);
    await renderer.unmount();
  });

  it('goes to the phone and to the bell when the cue names them', async () => {
    const renderer = await mount({ cue: { id: 1, cue: { kind: 'visit', target: 'phone' } } });
    await renderer.advanceFrames(600, DT);
    const lantern = object(renderer.scene.findByProps({ name: 'lantern' }));
    expect(lantern.position.x).toBeCloseTo(PHONE.x, 2);
    expect(lantern.position.z).toBeCloseTo(PHONE.z, 2);

    await renderer.update(<ShopWorld {...props({ cue: { id: 2, cue: { kind: 'visit', target: 'bell' } } })} />);
    await renderer.advanceFrames(600, DT);
    expect(lantern.position.x).toBeCloseTo(BELL.x, 2);
    expect(lantern.position.z).toBeCloseTo(BELL.z, 2);
    await renderer.unmount();
  });

  it('snaps to a station in one frame under reduced motion', async () => {
    const renderer = await mount({
      reducedMotion: true,
      cue: { id: 1, cue: { kind: 'visit', target: 'inventory' } },
    });
    const lantern = object(renderer.scene.findByProps({ name: 'lantern' }));
    const stop = pointOnRail(railParam(...stationFront(slotAt(0))));
    expect(lantern.position.x).toBeCloseTo(stop[0], 2);
    expect(lantern.position.z).toBeCloseTo(stop[1], 2);
    await renderer.unmount();
  });

  it('turns the light amber on an alert cue and back to warm afterwards', async () => {
    const renderer = await mount({ cue: { id: 1, cue: { kind: 'alert' } } });
    await renderer.advanceFrames(30, DT);
    const light = renderer.scene.findByProps({ name: 'lantern-light' }).instance as THREE.PointLight;
    expect(light.color.getHex()).toBe(AMBER);

    await renderer.advanceFrames(180, DT);
    expect(light.color.getHex()).toBe(WARM);
    await renderer.unmount();
  });
});

describe('ShopWorld bell', () => {
  it('swings on a ring cue and comes to rest', async () => {
    const renderer = await mount({ cue: { id: 1, cue: { kind: 'ring' } } });
    await renderer.advanceFrames(10, DT);
    const bell = object(renderer.scene.findByProps({ name: 'bell' }));
    expect(Math.abs(bell.rotation.z)).toBeGreaterThan(0.01);

    await renderer.advanceFrames(400, DT);
    expect(bell.rotation.z).toBe(0);
    await renderer.unmount();
  });
});

describe('ShopWorld phone', () => {
  it('shows the bubble on an inbound cue and hides it on a reply cue', async () => {
    const renderer = await mount({ cue: { id: 1, cue: { kind: 'inbound', text: '2 bags basmati' } } });
    await renderer.advanceFrames(120, DT);
    const bubble = object(renderer.scene.findByProps({ name: 'phone-bubble' }));
    expect(bubble.scale.x).toBeGreaterThan(0.9);

    await renderer.update(<ShopWorld {...props({ cue: { id: 2, cue: { kind: 'reply', delivered: true } } })} />);
    await renderer.advanceFrames(120, DT);
    expect(bubble.scale.x).toBeLessThan(0.1);
    await renderer.unmount();
  });
});

describe('ShopWorld stations', () => {
  it('grows a station from nothing on mount', async () => {
    const renderer = await ReactThreeTestRenderer.create(<ShopWorld {...props()} />);
    await renderer.advanceFrames(2, DT);
    const station = object(renderer.scene.findByProps({ name: 'station-group-inventory' }));
    expect(station.scale.x).toBeGreaterThan(0);
    expect(station.scale.x).toBeLessThan(1);

    await renderer.advanceFrames(300, DT);
    expect(station.scale.x).toBe(1);
    await renderer.unmount();
  });

  it('shows a station at full size at once under reduced motion', async () => {
    const renderer = await mount({ reducedMotion: true });
    const station = object(renderer.scene.findByProps({ name: 'station-group-inventory' }));
    expect(station.scale.x).toBe(1);
    await renderer.unmount();
  });

  it('calls onSelect with the key of a clicked station, the phone and the bell', async () => {
    const onSelect = vi.fn();
    const renderer = await mount({ onSelect });
    await renderer.fireEvent(renderer.scene.findByProps({ name: 'station-inventory' }), 'onClick');
    await renderer.fireEvent(renderer.scene.findByProps({ name: 'phone' }), 'onClick');
    await renderer.fireEvent(renderer.scene.findByProps({ name: 'bell-stand' }), 'onClick');
    expect(onSelect.mock.calls).toEqual([['inventory'], ['phone'], ['bell']]);
    await renderer.unmount();
  });
});
