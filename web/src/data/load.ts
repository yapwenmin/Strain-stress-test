import type { Index, Scan } from "./types";

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`./data/${path}`);
  if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
  return (await response.json()) as T;
}

const scans = new Map<string, Promise<Scan>>();

export const loadIndex = (): Promise<Index> => getJson<Index>("index.json");

/** Load one molecule; repeated calls share the same request. */
export function loadScan(id: string): Promise<Scan> {
  let scan = scans.get(id);
  if (!scan) {
    scan = getJson<Scan>(`${id}.json`);
    scan.catch(() => scans.delete(id));
    scans.set(id, scan);
  }
  return scan;
}
