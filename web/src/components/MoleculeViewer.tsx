import { useEffect, useMemo, useRef, useState } from "react";
import { blend } from "../data/interpolate";
import type { Scan } from "../data/types";

type Library = typeof import("3dmol");
type Viewer = ReturnType<Library["createViewer"]>;

const STAGE = "#101a2b";
/** Strain at which an atom glows at full strength, kcal/mol. */
const FULL_STRAIN = 1.5;
const GLOW = "255, 177, 59";
/** Usual element colours, lightened where needed to read on the dark stage. */
const ELEMENTS: Record<string, string> = {
  H: "#e4e8ef",
  C: "#8d98aa",
  N: "#4f7dff",
  O: "#f0524f",
  F: "#7fd66b",
  S: "#f2cf3d",
  Cl: "#3fbf5a",
};

/** Pixels kept free around the outermost atom centres. */
const MARGIN = 36;

/**
 * Turn every geometry of a scan to the display orientation and centre the space
 * they sweep on the origin, so that framing needs a zoom but no panning.
 */
function orient(positions: number[][]): number[][] {
  const [sx, cx] = [Math.sin((-70 * Math.PI) / 180), Math.cos((-70 * Math.PI) / 180)];
  const [sy, cy] = [Math.sin((20 * Math.PI) / 180), Math.cos((20 * Math.PI) / 180)];
  const low = [Infinity, Infinity, Infinity];
  const high = [-Infinity, -Infinity, -Infinity];
  const turned = positions.map((row) => {
    const out = new Array<number>(row.length);
    for (let i = 0; i < row.length; i += 3) {
      const y = cx * row[i + 1]! - sx * row[i + 2]!;
      const z = sx * row[i + 1]! + cx * row[i + 2]!;
      const point = [cy * row[i]! + sy * z, y, cy * z - sy * row[i]!];
      point.forEach((value, axis) => {
        out[i + axis] = value;
        low[axis] = Math.min(low[axis]!, value);
        high[axis] = Math.max(high[axis]!, value);
      });
    }
    return out;
  });
  return turned.map((row) => row.map((v, i) => v - (low[i % 3]! + high[i % 3]!) / 2));
}

/** Zoom so that every geometry of the scan stays in view. */
function fit(view: Viewer, element: HTMLElement, positions: number[][]): void {
  const width = element.clientWidth;
  const height = element.clientHeight;
  if (width <= 2 * MARGIN || height <= 2 * MARGIN) return;
  const points = positions.flatMap((row) =>
    Array.from({ length: row.length / 3 }, (_, i) => ({
      x: row[3 * i]!,
      y: row[3 * i + 1]!,
      z: row[3 * i + 2]!,
    })),
  );
  // The projection is in perspective, so a second pass corrects the first.
  for (let pass = 0; pass < 2; pass++) {
    view.render();
    const centre = view.modelToScreen({ x: 0, y: 0, z: 0 }) as unknown as { x: number; y: number };
    const screen = view.modelToScreen(points) as unknown as { x: number; y: number }[];
    const reachX = Math.max(...screen.map((p) => Math.abs(p.x - centre.x)));
    const reachY = Math.max(...screen.map((p) => Math.abs(p.y - centre.y)));
    view.zoom(Math.min((width / 2 - MARGIN) / reachX, (height / 2 - MARGIN) / reachY));
  }
}

interface Halo {
  x: number;
  y: number;
  z: number;
  /** From 0 (relaxed) to 1 (fully strained). */
  amount: number;
}

/** Paint a soft halo over every strained atom, following the current view. */
function paintGlow(view: Viewer, canvas: HTMLCanvasElement, halos: Halo[]): void {
  const context = canvas.getContext("2d");
  if (!context) return;
  const ratio = window.devicePixelRatio || 1;
  const box = canvas.getBoundingClientRect();
  canvas.width = box.width * ratio;
  canvas.height = box.height * ratio;
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  const project = (point: { x: number; y: number; z: number }) =>
    view.modelToScreen(point) as unknown as { x: number; y: number };
  // Pixels per angstrom: the longest of the three projected unit axes.
  const origin = project({ x: 0, y: 0, z: 0 });
  const unit = Math.max(
    ...[
      { x: 1, y: 0, z: 0 },
      { x: 0, y: 1, z: 0 },
      { x: 0, y: 0, z: 1 },
    ].map((axis) => {
      const end = project(axis);
      return Math.hypot(end.x - origin.x, end.y - origin.y);
    }),
  );
  for (const halo of halos) {
    const at = project(halo);
    const x = at.x - box.left - window.scrollX;
    const y = at.y - box.top - window.scrollY;
    const radius = unit * (0.6 + 0.4 * halo.amount);
    const fill = context.createRadialGradient(x, y, 0, x, y, radius);
    fill.addColorStop(0, `rgba(${GLOW}, ${0.55 * halo.amount})`);
    fill.addColorStop(0.5, `rgba(${GLOW}, ${0.3 * halo.amount})`);
    fill.addColorStop(1, `rgba(${GLOW}, 0)`);
    context.fillStyle = fill;
    context.fillRect(x - radius, y - radius, 2 * radius, 2 * radius);
  }
}

interface Props {
  scan: Scan | null;
  angle: number;
  label: string;
}

/** Ball-and-stick view of the twisted molecule, with a glow on strained atoms. */
export function MoleculeViewer({ scan, angle, label }: Props) {
  const host = useRef<HTMLDivElement>(null);
  const viewer = useRef<Viewer | null>(null);
  const framed = useRef<number[][] | null>(null);
  const glow = useRef<HTMLCanvasElement>(null);
  const halos = useRef<Halo[]>([]);
  const positions = useMemo(() => (scan ? orient(scan.positions) : null), [scan]);
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const element = host.current;
    import("3dmol")
      .then((module) => {
        if (cancelled || !element) return;
        viewer.current = module.createViewer(element, { backgroundColor: STAGE, antialias: true });
        viewer.current.setViewChangeCallback(() => {
          if (viewer.current && glow.current) {
            paintGlow(viewer.current, glow.current, halos.current);
          }
        });
        setReady(true);
      })
      .catch(() => setFailed(true));
    // Scrolling the page must not zoom the molecule.
    const stopZoom = (event: Event) => event.stopPropagation();
    element?.addEventListener("wheel", stopZoom, { capture: true });
    const observer = new ResizeObserver(() => {
      viewer.current?.resize();
      if (viewer.current && element && framed.current) {
        fit(viewer.current, element, framed.current);
        viewer.current.render();
        if (glow.current) paintGlow(viewer.current, glow.current, halos.current);
      }
    });
    if (element) observer.observe(element);
    return () => {
      cancelled = true;
      element?.removeEventListener("wheel", stopZoom, { capture: true });
      observer.disconnect();
      viewer.current?.clear();
      viewer.current = null;
      framed.current = null;
      element?.replaceChildren();
      setReady(false);
    };
  }, []);

  useEffect(() => {
    const view = viewer.current;
    if (!ready || !view || !scan || !positions) return;
    const xyz = blend(positions, scan.angles, angle);
    const strain = blend(scan.atomStrain, scan.angles, angle);
    const bonded: number[][] = scan.elements.map(() => []);
    const orders: number[][] = scan.elements.map(() => []);
    for (const [a, b, order] of scan.bonds) {
      bonded[a]!.push(b);
      orders[a]!.push(order);
      bonded[b]!.push(a);
      orders[b]!.push(order);
    }
    view.removeAllModels();
    const model = view.addModel();
    model.addAtoms(
      scan.elements.map((elem, i) => ({
        elem,
        x: xyz[3 * i]!,
        y: xyz[3 * i + 1]!,
        z: xyz[3 * i + 2]!,
        serial: i,
        bonds: bonded[i]!,
        bondOrder: orders[i]!,
      })),
    );
    scan.elements.forEach((elem, i) => {
      const color = ELEMENTS[elem] ?? "#d48cff";
      const hydrogen = elem === "H";
      view.setStyle(
        { serial: i },
        {
          sphere: { radius: hydrogen ? 0.17 : 0.3, color },
          stick: { radius: hydrogen ? 0.065 : 0.09, color },
        },
      );
    });
    if (framed.current !== positions && host.current) {
      framed.current = positions;
      view.setView([0, 0, 0, 0, 0, 0, 0, 1]);
      fit(view, host.current, positions);
    }
    // Faint values are left out: they would only haze the whole molecule.
    halos.current = strain.flatMap((value, i) => {
      const amount = Math.min(1, value / FULL_STRAIN);
      return amount > 0.15
        ? [{ x: xyz[3 * i]!, y: xyz[3 * i + 1]!, z: xyz[3 * i + 2]!, amount }]
        : [];
    });
    view.render();
    if (glow.current) paintGlow(view, glow.current, halos.current);
  }, [ready, scan, positions, angle]);

  return (
    <div className="relative h-full w-full overflow-hidden bg-stage">
      <div ref={host} className="absolute inset-0" role="img" aria-label={label} />
      <canvas ref={glow} className="pointer-events-none absolute inset-0 h-full w-full" />
      {failed && (
        <p className="absolute inset-0 grid place-items-center p-6 text-center text-[#c3ccdb]">
          The 3D view could not start in this browser. The energy plot still works.
        </p>
      )}
    </div>
  );
}
