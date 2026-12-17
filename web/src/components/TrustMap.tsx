import { Group } from "@visx/group";
import { scaleLog } from "@visx/scale";
import { LinePath } from "@visx/shape";
import { useState } from "react";
import type { Index, TrustPoint } from "../data/types";
import { useDarkMode, useWidth } from "../hooks";

const X_TICKS = [2, 5, 10, 20, 50, 100];
const Y_TICKS = [0.2, 0.5, 1, 2, 5, 10, 20, 50, 100];
const DATASETS: Record<string, string> = {
  torsionnet500: "TorsionNet-500",
  wiggle150: "Wiggle150",
};

/** Keep labels at least `gap` apart, each crowded group staying centred on its lines. */
function separate(positions: number[], gap: number): number[] {
  const mean = (group: number[]) => group.reduce((sum, i) => sum + positions[i]!, 0) / group.length;
  const groups: number[][] = [];
  for (const i of positions.map((_, k) => k).sort((a, b) => positions[a]! - positions[b]!)) {
    groups.push([i]);
    while (groups.length > 1) {
      const [above, below] = groups.slice(-2) as [number[], number[]];
      if (mean(below) - mean(above) >= ((above.length + below.length) / 2) * gap) break;
      groups.splice(-2, 2, [...above, ...below]);
    }
  }
  const out = [...positions];
  for (const group of groups) {
    const centre = mean(group);
    group.forEach((i, k) => (out[i] = centre + (k - (group.length - 1) / 2) * gap));
  }
  return out;
}

/** Mean error against strain, one line per method, on log axes. */
export function TrustMap({ index }: { index: Index }) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [active, setActive] = useState<TrustPoint | null>(null);
  const dark = useDarkMode();
  const narrow = width < 560;
  const height = narrow ? 380 : 460;
  const margin = { top: 16, right: narrow ? 118 : 130, bottom: 48, left: 48 };
  const innerWidth = Math.max(0, width - margin.left - margin.right);
  const innerHeight = height - margin.top - margin.bottom;
  const maes = index.trustMap.map((p) => p.mae);
  const low = Math.min(...maes) * 0.8;
  const high = Math.max(...maes) * 1.2;
  const x = scaleLog<number>({ domain: [1.5, 150], range: [0, innerWidth] });
  const y = scaleLog<number>({ domain: [low, high], range: [innerHeight, 0] });
  const series = index.methods.map((method) => ({
    method,
    colour: dark ? method.colourDark : method.colour,
    points: index.trustMap
      .filter((p) => p.method === method.key)
      .sort((a, b) => a.strain - b.strain),
  }));
  const labels = separate(
    series.map((s) => y(s.points.at(-1)?.mae ?? 1)),
    18,
  );
  const gapLeft = x(index.gap[0]);
  const gapWidth = Math.max(0, x(index.gap[1]) - gapLeft);

  return (
    <div ref={ref} className="w-full">
      {width > 0 && (
        <svg
          width={width}
          height={height}
          role="img"
          aria-label="Mean absolute error against strain energy for every method"
        >
          <Group left={margin.left} top={margin.top}>
            <rect x={gapLeft} width={gapWidth} height={innerHeight} fill="var(--color-panel)" />
            <text
              x={gapLeft + gapWidth / 2}
              y={18}
              textAnchor="middle"
              fontSize={13}
              fill="var(--color-muted)"
            >
              {narrow ? "no data" : "no reference data"}
            </text>
            {Y_TICKS.filter((t) => t >= low && t <= high).map((tick) => (
              <g key={tick} transform={`translate(0,${y(tick)})`}>
                <line
                  x2={innerWidth}
                  stroke={tick === 1 ? "var(--color-muted)" : "var(--color-rule)"}
                />
                <text x={-10} dy="0.32em" textAnchor="end" fontSize={13} fill="var(--color-muted)">
                  {tick}
                </text>
              </g>
            ))}
            {X_TICKS.map((tick) => (
              <text
                key={tick}
                x={x(tick)}
                y={innerHeight + 20}
                textAnchor="middle"
                fontSize={13}
                fill="var(--color-muted)"
              >
                {tick}
              </text>
            ))}
            <text
              x={innerWidth / 2}
              y={innerHeight + 41}
              textAnchor="middle"
              fontSize={13}
              fill="var(--color-muted)"
            >
              Reference strain (kcal/mol)
            </text>
            <text
              transform={`translate(-37,${innerHeight / 2}) rotate(-90)`}
              textAnchor="middle"
              fontSize={13}
              fill="var(--color-muted)"
            >
              Mean absolute error (kcal/mol)
            </text>
            {series.map(({ method, points, colour }) =>
              Object.keys(DATASETS).map((dataset) => (
                <LinePath
                  key={method.key + dataset}
                  data={points.filter((p) => p.dataset === dataset)}
                  x={(p) => x(p.strain)}
                  y={(p) => y(p.mae)}
                  stroke={colour}
                  strokeWidth={2.5}
                  strokeDasharray={method.dash.join(" ")}
                />
              )),
            )}
            {series.map(({ method, points, colour }, i) => (
              <g key={method.key}>
                {points.map((p) => (
                  <g key={p.dataset + p.bin} onPointerEnter={() => setActive(p)}>
                    <circle cx={x(p.strain)} cy={y(p.mae)} r={14} fill="transparent" />
                    <circle
                      cx={x(p.strain)}
                      cy={y(p.mae)}
                      r={active === p ? 7 : 4.5}
                      fill={colour}
                      stroke="var(--color-page)"
                      strokeWidth={2}
                    />
                  </g>
                ))}
                <text
                  x={innerWidth + (narrow ? 8 : 12)}
                  y={labels[i]}
                  dy="0.32em"
                  fontSize={narrow ? 13 : 14}
                  fill="var(--color-ink)"
                >
                  {method.label}
                </text>
              </g>
            ))}
          </Group>
        </svg>
      )}
      <p className="min-h-10 text-sm text-muted" aria-live="polite">
        {active
          ? `${index.methods.find((m) => m.key === active.method)?.label}, ${DATASETS[active.dataset]}, strain ${active.bin} kcal/mol: mean error ${active.mae.toFixed(2)} over ${active.n.toLocaleString("en")} geometries`
          : "Point at or tap a marker for its exact value."}
      </p>
    </div>
  );
}
