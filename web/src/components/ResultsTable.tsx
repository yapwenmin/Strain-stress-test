import type { Index } from "../data/types";
import { Swatch } from "./Swatch";

const time = (ms: number) => (ms < 1 ? "under 1 ms" : `${ms.toFixed(0)} ms`);

/** Accuracy on both datasets and the cost of one energy. */
export function ResultsTable({ index }: { index: Index }) {
  const find = (dataset: string, method: string) =>
    index.overall.find((row) => row.dataset === dataset && row.method === method);
  const best = (dataset: string) =>
    Math.min(...index.overall.filter((r) => r.dataset === dataset).map((r) => r.mae));
  const cell = (dataset: string, method: string) => {
    const mae = find(dataset, method)?.mae ?? Number.NaN;
    const top = mae === best(dataset);
    return (
      <td className={`py-2.5 pl-3 text-right tabular-nums ${top ? "font-bold" : ""}`}>
        {mae.toFixed(2)}
      </td>
    );
  };
  return (
    <table className="w-full text-left">
      <thead className="align-bottom text-sm text-muted">
        <tr className="border-b border-rule">
          <th className="py-2 font-normal">Mean error, kcal/mol</th>
          <th className="py-2 pl-3 text-right font-normal">Gentle twists</th>
          <th className="py-2 pl-3 text-right font-normal">Highly strained</th>
          <th className="py-2 pl-3 text-right font-normal">Time</th>
        </tr>
      </thead>
      <tbody>
        {index.methods.map((m) => (
          <tr key={m.key} className="border-b border-rule">
            <th className="py-2.5 font-normal">
              <span className="flex items-center gap-3">
                <span className="hidden sm:block">
                  <Swatch method={m} />
                </span>
                <span className="sm:whitespace-nowrap">{m.label}</span>
              </span>
            </th>
            {cell("torsionnet500", m.key)}
            {cell("wiggle150", m.key)}
            <td className="py-2.5 pl-3 text-right whitespace-nowrap tabular-nums">
              {time(find("wiggle150", m.key)?.timeMs ?? Number.NaN)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
