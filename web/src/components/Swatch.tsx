import type { Method } from "../data/types";
import { useDarkMode } from "../hooks";

/** Line sample with the colour and dash of one method. */
export function Swatch({ method }: { method: Method }) {
  const dark = useDarkMode();
  return (
    <svg width={30} height={8} aria-hidden="true" className="flex-none">
      <line
        x2={30}
        y1={4}
        y2={4}
        stroke={dark ? method.colourDark : method.colour}
        strokeWidth={3}
        strokeDasharray={method.dash.join(" ")}
      />
    </svg>
  );
}
