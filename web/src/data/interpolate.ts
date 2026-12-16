import type { Scan } from "./types";

/** Index of the computed geometry closest to an angle. */
export function nearestFrame(angles: number[], angle: number): number {
  let best = 0;
  for (let i = 1; i < angles.length; i++) {
    if (Math.abs(angles[i]! - angle) < Math.abs(angles[best]! - angle)) best = i;
  }
  return best;
}

/** Blend the two computed geometries on either side of an angle, for drawing only. */
export function blend(rows: number[][], angles: number[], angle: number): number[] {
  let hi = angles.findIndex((a) => a >= angle);
  if (hi <= 0) hi = 1;
  const lo = hi - 1;
  const t = Math.min(1, Math.max(0, (angle - angles[lo]!) / (angles[hi]! - angles[lo]!)));
  const a = rows[lo]!;
  const b = rows[hi]!;
  return a.map((v, i) => v + (b[i]! - v) * t);
}

/** Angle of the relaxed geometry. */
export function relaxedAngle(scan: Scan): number {
  return scan.angles[scan.reference.lastIndexOf(0)] ?? 180;
}

/** Angle with the highest reference energy. */
export function peakAngle(scan: Scan): number {
  return scan.angles[scan.reference.indexOf(Math.max(...scan.reference))] ?? 0;
}
