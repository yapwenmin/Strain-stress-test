import type { Drawing, MoleculeEntry } from "../data/types";

/** Flat structure drawing from precomputed 2D coordinates. */
function Structure({ drawing }: { drawing: Drawing }) {
  const xs = drawing.xy.map((p) => p[0]);
  const ys = drawing.xy.map((p) => -p[1]);
  const pad = 0.9;
  const left = Math.min(...xs) - pad;
  const top = Math.min(...ys) - pad;
  const box = [left, top, Math.max(...xs) + pad - left, Math.max(...ys) + pad - top];
  return (
    <svg viewBox={box.join(" ")} className="h-20 w-full" aria-hidden="true">
      {drawing.bonds.flatMap(([a, b, order]) => {
        const dx = xs[b]! - xs[a]!;
        const dy = ys[b]! - ys[a]!;
        const length = Math.hypot(dx, dy) || 1;
        return Array.from({ length: order }, (_, i) => {
          const shift = (i - (order - 1) / 2) * 0.24;
          const ox = (-dy / length) * shift;
          const oy = (dx / length) * shift;
          return (
            <line
              key={`${a}-${b}-${i}`}
              x1={xs[a]! + ox}
              y1={ys[a]! + oy}
              x2={xs[b]! + ox}
              y2={ys[b]! + oy}
              stroke="currentColor"
              strokeWidth={0.08}
              strokeLinecap="round"
            />
          );
        });
      })}
      {drawing.atoms.map((symbol, i) =>
        symbol === "C" ? null : (
          <g key={i}>
            <circle cx={xs[i]} cy={ys[i]} r={0.42} fill="var(--tile)" />
            <text
              x={xs[i]}
              y={ys[i]}
              dy="0.34em"
              textAnchor="middle"
              fontSize={0.72}
              fontWeight={600}
              fill="currentColor"
            >
              {symbol}
            </text>
          </g>
        ),
      )}
    </svg>
  );
}

interface Props {
  molecules: MoleculeEntry[];
  selected: string;
  onSelect: (id: string) => void;
}

const GROUPS = [
  { key: "typical", title: "Typical scans" },
  { key: "hard", title: "Hardest scan for each method" },
] as const;

/** Thumbnails of the available scans, split by the rule that picked them. */
export function MoleculePicker({ molecules, selected, onSelect }: Props) {
  return (
    <div className="grid gap-8 lg:grid-cols-2">
      {GROUPS.map((group) => (
        <section key={group.key}>
          <h3 className="mb-3 font-semibold">{group.title}</h3>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            {molecules
              .filter((m) => m.group === group.key)
              .map((m) => {
                const active = m.molecule === selected;
                const tone = active
                  ? "bg-stage text-white [--tile:#101a2b]"
                  : "bg-panel [--tile:var(--color-panel)] hover:ring-2 hover:ring-rule";
                return (
                  <button
                    key={m.molecule}
                    type="button"
                    aria-pressed={active}
                    onClick={() => onSelect(m.molecule)}
                    className={`min-w-0 rounded-lg p-3 text-left ${tone}`}
                  >
                    <Structure drawing={m.drawing} />
                    <span className="mt-2 block text-sm leading-snug">
                      {group.key === "hard" ? m.reason : m.drawing.formula}
                    </span>
                  </button>
                );
              })}
          </div>
        </section>
      ))}
    </div>
  );
}
