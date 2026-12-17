import { Group } from "@visx/group";
import { scaleLinear } from "@visx/scale";
import { LinePath } from "@visx/shape";
import type { PointerEvent } from "react";
import type { Method, Scan } from "../data/types";
import { useDarkMode, useWidth } from "../hooks";

const MARGIN = { top: 14, right: 14, bottom: 44, left: 48 };

interface Props {
  scan: Scan | null;
  methods: Method[];
  hidden: ReadonlySet<string>;
  focus: string | null;
  angle: number;
  frame: number;
  onChange: (angle: number) => void;
}

/** Energy against dihedral angle. The marker follows the slider and can be dragged. */
export function EnergyPlot({ scan, methods, hidden, focus, angle, frame, onChange }: Props) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const dark = useDarkMode();
  const height = width < 480 ? 270 : 340;
  const innerWidth = Math.max(0, width - MARGIN.left - MARGIN.right);
  const innerHeight = height - MARGIN.top - MARGIN.bottom;
  const shown = methods.filter((m) => !hidden.has(m.key));
  const values = scan ? [scan.reference, ...shown.map((m) => scan.methods[m.key]!)].flat() : [0, 1];
  const y = scaleLinear<number>({
    domain: [Math.min(0, ...values), Math.max(...values) * 1.05],
    range: [innerHeight, 0],
    nice: true,
  });
  const x = scaleLinear<number>({ domain: [-180, 180], range: [0, innerWidth] });

  const faded = (key: string) =>
    focus !== null && focus !== key && !hidden.has(focus) ? 0.15 : 1;

  const drag = (event: PointerEvent<SVGRectElement>) => {
    if (event.type === "pointermove" && event.buttons === 0) return;
    const box = event.currentTarget.getBoundingClientRect();
    onChange(Math.min(180, Math.max(-180, x.invert(event.clientX - box.left))));
  };

  return (
    <div ref={ref} className="w-full" style={{ height }}>
      {scan && width > 0 && (
        <svg
          width={width}
          height={height}
          role="img"
          aria-label="Energy against dihedral angle for the reference and every method"
        >
          <Group left={MARGIN.left} top={MARGIN.top}>
            {y.ticks(5).map((tick) => (
              <g key={tick} transform={`translate(0,${y(tick)})`}>
                <line x2={innerWidth} stroke="var(--color-rule)" />
                <text x={-10} dy="0.32em" textAnchor="end" fontSize={13} fill="var(--color-muted)">
                  {tick}
                </text>
              </g>
            ))}
            {[-180, -90, 0, 90, 180].map((tick) => (
              <text
                key={tick}
                x={x(tick)}
                y={innerHeight + 20}
                textAnchor={tick === 180 ? "end" : "middle"}
                fontSize={13}
                fill="var(--color-muted)"
              >
                {tick}
              </text>
            ))}
            <text
              x={innerWidth / 2}
              y={innerHeight + 39}
              textAnchor="middle"
              fontSize={13}
              fill="var(--color-muted)"
            >
              Dihedral angle (degrees)
            </text>
            <text
              transform={`translate(-36,${innerHeight / 2}) rotate(-90)`}
              textAnchor="middle"
              fontSize={13}
              fill="var(--color-muted)"
            >
              Energy (kcal/mol)
            </text>
            {shown.map((m) => (
              <LinePath
                key={m.key}
                data={scan.methods[m.key]!}
                x={(_, i) => x(scan.angles[i]!)}
                y={(v) => y(v)}
                stroke={dark ? m.colourDark : m.colour}
                strokeWidth={focus === m.key ? 3.5 : 2}
                opacity={faded(m.key)}
                strokeDasharray={m.dash.join(" ")}
                strokeLinejoin="round"
              />
            ))}
            <LinePath
              data={scan.reference}
              x={(_, i) => x(scan.angles[i]!)}
              y={(v) => y(v)}
              stroke="var(--color-ink)"
              strokeWidth={3.5}
              strokeLinejoin="round"
            />
            <line
              x1={x(angle)}
              x2={x(angle)}
              y2={innerHeight}
              stroke="var(--color-ink)"
              strokeWidth={1.5}
            />
            {shown.map((m) => (
              <circle
                key={m.key}
                cx={x(scan.angles[frame]!)}
                cy={y(scan.methods[m.key]![frame]!)}
                r={4.5}
                opacity={faded(m.key)}
                fill={dark ? m.colourDark : m.colour}
                stroke="var(--color-page)"
                strokeWidth={2}
              />
            ))}
            <circle
              cx={x(scan.angles[frame]!)}
              cy={y(scan.reference[frame]!)}
              r={5.5}
              fill="var(--color-ink)"
              stroke="var(--color-page)"
              strokeWidth={2}
            />
            <rect
              width={innerWidth}
              height={innerHeight}
              fill="transparent"
              style={{ cursor: "ew-resize", touchAction: "pan-y" }}
              onPointerDown={(event) => {
                event.currentTarget.setPointerCapture(event.pointerId);
                drag(event);
              }}
              onPointerMove={drag}
            />
          </Group>
        </svg>
      )}
    </div>
  );
}
