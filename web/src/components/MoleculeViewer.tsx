import { useEffect, useMemo, useRef, useState } from "react";
import { blend } from "../data/interpolate";
import type { Scan } from "../data/types";

type Library = typeof import("3dmol");
type Viewer = ReturnType<Library["createViewer"]>;

const STAGE = "#101a2b";
/** Strain at which an atom reaches full brightness, kcal/mol. */
const FULL_STRAIN = 1.5;
const RAMP: [number, [number, number, number]][] = [
  [0, [104, 120, 146]],
  [0.5, [240, 120, 50]],
  [1, [255, 226, 130]],
];

function strainColour(value: number): string {
  const t = Math.min(1, Math.max(0, value / FULL_STRAIN));
  const upper = Math.max(1, RAMP.findIndex(([stop]) => stop >= t));
  const [t0, c0] = RAMP[upper - 1]!;
  const [t1, c1] = RAMP[upper]!;
  const f = (t - t0) / (t1 - t0);
  const hex = c0.map((v, i) =>
    Math.round(v + (c1[i]! - v) * f)
      .toString(16)
      .padStart(2, "0"),
  );
  return `#${hex.join("")}`;
}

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

interface Props {
  scan: Scan | null;
  angle: number;
  label: string;
}

/** Ball-and-stick view of the twisted molecule, atoms coloured by estimated strain. */
export function MoleculeViewer({ scan, angle, label }: Props) {
  const host = useRef<HTMLDivElement>(null);
  const viewer = useRef<Viewer | null>(null);
  const framed = useRef<number[][] | null>(null);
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
    for (const [a, b] of scan.bonds) {
      bonded[a]!.push(b);
      bonded[b]!.push(a);
    }
    view.removeAllModels();
    view.removeAllLabels();
    const model = view.addModel();
    model.addAtoms(
      scan.elements.map((elem, i) => ({
        elem,
        x: xyz[3 * i]!,
        y: xyz[3 * i + 1]!,
        z: xyz[3 * i + 2]!,
        serial: i,
        bonds: bonded[i]!,
        bondOrder: bonded[i]!.map(() => 1),
      })),
    );
    scan.elements.forEach((elem, i) => {
      const color = strainColour(strain[i]!);
      const hydrogen = elem === "H";
      view.setStyle(
        { serial: i },
        {
          sphere: { radius: hydrogen ? 0.2 : 0.38, color },
          stick: { radius: hydrogen ? 0.07 : 0.12, color },
        },
      );
      if (elem !== "H" && elem !== "C") {
        view.addLabel(elem, {
          position: { x: xyz[3 * i]!, y: xyz[3 * i + 1]!, z: xyz[3 * i + 2]! },
          fontSize: 13,
          fontColor: "#0b1220",
          backgroundOpacity: 0,
          alignment: "center",
          inFront: true,
        } as never);
      }
    });
    if (framed.current !== positions && host.current) {
      framed.current = positions;
      view.setView([0, 0, 0, 0, 0, 0, 0, 1]);
      fit(view, host.current, positions);
    }
    view.render();
  }, [ready, scan, positions, angle]);

  return (
    <div className="relative h-full w-full overflow-hidden bg-stage">
      <div ref={host} className="absolute inset-0" role="img" aria-label={label} />
      {failed && (
        <p className="absolute inset-0 grid place-items-center p-6 text-center text-[#c3ccdb]">
          The 3D view could not start in this browser. The energy plot still works.
        </p>
      )}
    </div>
  );
}
