import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { CRATE } from './places';

export const COLORS = {
  wall: '#f6f3ec',
  dado: '#0f766e',
  dadoCap: '#d7e7df',
  floor: '#cdbfa8',
  steel: '#9aa5ad',
  steelDark: '#3f4a52',
  wood: '#a9743c',
  woodDark: '#7a5229',
  jute: '#c9a56b',
  stock: '#15803d',
  board: '#f1ece2',
  cork: '#b98a5e',
  stone: '#e9e4da',
  brass: '#c9962b',
  paper: '#fffdf7',
  ink: '#1f2937',
  screenOn: '#34d399',
  screenOff: '#475569',
  bubble: '#10b981',
  warm: '#ffc46b',
  amber: '#f59e0b',
  highlight: '#10b981'
} as const;

function standard(color: string, roughness = 0.85, metalness = 0): THREE.MeshStandardMaterial {
  return new THREE.MeshStandardMaterial({ color, roughness, metalness });
}

/** Materials shared by every part of the shop. */
export const materials = {
  wall: standard(COLORS.wall, 0.95),
  dado: standard(COLORS.dado, 0.8),
  dadoCap: standard(COLORS.dadoCap, 0.8),
  floor: standard(COLORS.floor, 0.9),
  steel: standard(COLORS.steel, 0.45, 0.6),
  steelDark: standard(COLORS.steelDark, 0.5, 0.5),
  wood: standard(COLORS.wood, 0.8),
  woodDark: standard(COLORS.woodDark, 0.85),
  jute: standard(COLORS.jute, 0.95),
  stock: standard(COLORS.stock, 0.7),
  board: standard(COLORS.board, 0.95),
  cork: standard(COLORS.cork, 0.95),
  stone: standard(COLORS.stone, 0.6),
  brass: standard(COLORS.brass, 0.35, 0.8),
  paper: standard(COLORS.paper, 0.9),
  ink: standard(COLORS.ink, 0.5),
  screenOn: new THREE.MeshStandardMaterial({
    color: COLORS.screenOn,
    emissive: COLORS.screenOn,
    emissiveIntensity: 0.9,
    roughness: 0.4
  }),
  screenOff: standard(COLORS.screenOff, 0.4),
  bubble: standard(COLORS.bubble, 0.6),
  glass: new THREE.MeshStandardMaterial({
    color: '#fff3d6',
    emissive: COLORS.warm,
    emissiveIntensity: 1.4,
    roughness: 0.3
  }),
  /** Takes its colour from each instance. */
  tinted: standard('#ffffff', 0.85),
  highlight: new THREE.MeshBasicMaterial({ color: COLORS.highlight, transparent: true, opacity: 0.4 }),
  hit: new THREE.MeshBasicMaterial({ color: COLORS.highlight })
};

const TONE_COLORS: Record<string, string> = {
  neutral: '#e9dcc3',
  emerald: '#34d399',
  amber: '#fbbf24',
  red: '#f87171',
  sky: '#7dd3fc',
  violet: '#c4b5fd'
};

const toneMaterials = new Map<string, THREE.MeshStandardMaterial>();

/** The material for a badge tone, so that a 3D item has the colour of its status badge. */
export function toneMaterial(tone: string): THREE.MeshStandardMaterial {
  let material = toneMaterials.get(tone);
  if (!material) {
    material = standard(TONE_COLORS[tone] ?? TONE_COLORS.neutral, 0.85);
    toneMaterials.set(tone, material);
  }
  return material;
}

export function toneColor(tone: string): THREE.Color {
  return new THREE.Color(TONE_COLORS[tone] ?? TONE_COLORS.neutral);
}

/** An open crate: a floor and four walls as one geometry. */
function crateGeometry(): THREE.BufferGeometry {
  const { width: w, depth: d, height: h, wall: t } = CRATE;
  const parts = [
    new THREE.BoxGeometry(w, t, d).translate(0, t / 2, 0),
    new THREE.BoxGeometry(w, h, t).translate(0, h / 2, (d - t) / 2),
    new THREE.BoxGeometry(w, h, t).translate(0, h / 2, -(d - t) / 2),
    new THREE.BoxGeometry(t, h, d - 2 * t).translate(-(w - t) / 2, h / 2, 0),
    new THREE.BoxGeometry(t, h, d - 2 * t).translate((w - t) / 2, h / 2, 0)
  ];
  const merged = mergeGeometries(parts);
  parts.forEach((part) => part.dispose());
  return merged ?? new THREE.BoxGeometry(w, h, d).translate(0, h / 2, 0);
}

/** Geometries shared by every part of the shop. Each one has a unit size. */
export const geometries = {
  box: new THREE.BoxGeometry(1, 1, 1),
  /** A box that stands on its base, so that scaling it in Y grows it upward. */
  block: new THREE.BoxGeometry(1, 1, 1).translate(0, 0.5, 0),
  crate: crateGeometry(),
  cylinder: new THREE.CylinderGeometry(1, 1, 1, 24),
  bell: new THREE.CylinderGeometry(0.42, 1, 1, 24),
  sphere: new THREE.SphereGeometry(1, 16, 12)
};
