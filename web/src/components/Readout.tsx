import type { Method, Scan } from "../data/types";
import { Swatch } from "./Swatch";

/** Error thresholds, kcal/mol. One is the usual "chemical accuracy". */
const WARN = 1;
const BAD = 2;

/** One decimal, without a minus sign on zero. */
const oneDecimal = (value: number) => (Math.round(value * 10) / 10 + 0).toFixed(1);

interface Props {
  scan: Scan | null;
  methods: Method[];
  hidden: ReadonlySet<string>;
  frame: number;
  /** Slider position; may lie between two computed angles. */
  angle: number;
  onToggle: (key: string) => void;
  onFocus: (key: string | null) => void;
}

/** Energy and error of every method at the current angle. Rows switch lines on and off. */
export function Readout({ scan, methods, hidden, frame, angle, onToggle, onFocus }: Props) {
  const reference = scan?.reference[frame] ?? 0;
  const computed = scan?.angles[frame] ?? 0;
  const between = Math.round(angle) !== computed;
  return (
    <div>
      <div className="flex items-end gap-3 border-b border-rule pb-1 text-sm text-muted">
        <span className="min-w-0 flex-1">
          {between ? "Nearest computed angle" : "Computed angle"}: {computed}°
        </span>
        <span>Energy</span>
        <span className="w-28 pr-2 text-right">Difference</span>
      </div>
      <div className="flex items-center gap-3 border-b border-rule py-2 font-semibold">
        <svg width={30} height={8} aria-hidden="true" className="flex-none">
          <line x2={30} y1={4} y2={4} stroke="var(--color-ink)" strokeWidth={4} />
        </svg>
        <span className="min-w-0 flex-1">Reference</span>
        <span className="tabular-nums">{oneDecimal(reference)}</span>
        <span className="w-28" />
      </div>
      <ul>
        {methods.map((m) => {
          const energy = scan?.methods[m.key]?.[frame] ?? 0;
          const error = energy - reference;
          const size = Math.abs(error);
          const tone =
            size >= BAD
              ? "bg-bad-bg text-bad"
              : size >= WARN
                ? "bg-warn-bg text-warn"
                : "text-muted";
          const off = hidden.has(m.key);
          return (
            <li key={m.key}>
              <button
                type="button"
                aria-pressed={!off}
                title={off ? `Show ${m.label}` : `Hide ${m.label}`}
                onClick={() => onToggle(m.key)}
                onPointerEnter={(event) => event.pointerType === "mouse" && onFocus(m.key)}
                onPointerLeave={() => onFocus(null)}
                onFocus={(event) => event.target.matches(":focus-visible") && onFocus(m.key)}
                onBlur={() => onFocus(null)}
                className={`flex min-h-11 w-full items-center gap-3 border-b border-rule text-left hover:bg-panel ${off ? "opacity-50" : ""}`}
              >
                <Swatch method={m} />
                <span className={`min-w-0 flex-1 ${off ? "line-through" : ""}`}>{m.label}</span>
                <span className="tabular-nums">{oneDecimal(energy)}</span>
                <span className={`w-28 rounded px-2 py-1 text-right text-sm tabular-nums ${tone}`}>
                  {size >= BAD ? "far off " : size >= WARN ? "off " : ""}
                  {Math.round(size * 10) === 0 ? "±" : error > 0 ? "+" : "−"}
                  {size.toFixed(1)}
                </span>
              </button>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
