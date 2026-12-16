import { useEffect, useRef, useState, useSyncExternalStore, type RefObject } from "react";

/** Rendered width of an element, so charts are drawn at true size. */
export function useWidth<T extends HTMLElement>(): [RefObject<T | null>, number] {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    const observer = new ResizeObserver(() => setWidth(element.clientWidth));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  return [ref, width];
}

function useMedia(query: string): boolean {
  return useSyncExternalStore(
    (notify) => {
      const list = window.matchMedia(query);
      list.addEventListener("change", notify);
      return () => list.removeEventListener("change", notify);
    },
    () => window.matchMedia(query).matches,
  );
}

export const useDarkMode = (): boolean => useMedia("(prefers-color-scheme: dark)");
export const useReducedMotion = (): boolean => useMedia("(prefers-reduced-motion: reduce)");
