/** The JSON contract written by scripts/04_export_web.py. Energies are in kcal/mol. */

export interface Method {
  key: string;
  label: string;
  kind: string;
  colour: string;
  colourDark: string;
  dash: number[];
}

export interface Drawing {
  atoms: string[];
  xy: [number, number][];
  bonds: [number, number, number][];
  formula: string;
}

export interface MoleculeEntry {
  molecule: string;
  group: "typical" | "hard";
  reason: string;
  smiles: string;
  drawing: Drawing;
}

export interface TrustPoint {
  dataset: string;
  method: string;
  bin: string;
  n: number;
  strain: number;
  mae: number;
}

export interface OverallRow {
  dataset: string;
  method: string;
  n: number;
  mae: number;
  timeMs: number;
}

export interface Index {
  referenceLevel: string;
  methods: Method[];
  molecules: MoleculeEntry[];
  trustMap: TrustPoint[];
  gap: [number, number];
  overall: OverallRow[];
}

export interface Scan {
  id: string;
  smiles: string;
  elements: string[];
  bonds: [number, number, number][];
  torsion: [number, number, number, number];
  /** Degrees, ascending from -180 to 180 in steps of 15. */
  angles: number[];
  /** One flat [x, y, z, x, ...] list per angle, Angstrom. */
  positions: number[][];
  reference: number[];
  methods: Record<string, number[]>;
  /** Estimated strain per atom, one list per angle. */
  atomStrain: number[][];
}
