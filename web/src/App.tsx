import { useCallback, useEffect, useRef, useState } from "react";
import { EnergyPlot } from "./components/EnergyPlot";
import { MoleculePicker } from "./components/MoleculePicker";
import { MoleculeViewer } from "./components/MoleculeViewer";
import { Readout } from "./components/Readout";
import { ResultsTable } from "./components/ResultsTable";
import { TorsionSlider } from "./components/TorsionSlider";
import { TrustMap } from "./components/TrustMap";
import { nearestFrame, peakAngle, relaxedAngle } from "./data/interpolate";
import { loadIndex, loadScan } from "./data/load";
import type { Index, Scan } from "./data/types";
import { useReducedMotion } from "./hooks";

const REPOSITORY = "https://github.com/yapwenmin/Strain-stress-test";
/** Sweep speed of the play button, degrees per second. */
const SPEED = 60;

export function App() {
  const [index, setIndex] = useState<Index | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState("");
  const [scan, setScan] = useState<Scan | null>(null);
  const [angle, setAngle] = useState(180);
  const [playing, setPlaying] = useState(false);
  const [hidden, setHidden] = useState<ReadonlySet<string>>(new Set());
  const [focus, setFocus] = useState<string | null>(null);
  const reducedMotion = useReducedMotion();
  const stage = useRef<HTMLElement>(null);

  useEffect(() => {
    loadIndex()
      .then((data) => {
        setIndex(data);
        setSelected(data.molecules.find((m) => m.group === "typical")?.molecule ?? "");
      })
      .catch((reason: Error) => setError(reason.message));
  }, []);

  useEffect(() => {
    if (!selected) return;
    let stale = false;
    loadScan(selected)
      .then((data) => {
        if (stale) return;
        setScan(data);
        // Motion shows the finding unprompted; without motion, start at the barrier.
        setAngle(reducedMotion ? peakAngle(data) : relaxedAngle(data));
        setPlaying(!reducedMotion);
      })
      .catch((reason: Error) => setError(reason.message));
    return () => {
      stale = true;
    };
  }, [selected, reducedMotion]);

  useEffect(() => {
    if (!playing) return;
    let previous = performance.now();
    let request = requestAnimationFrame(function step(now) {
      const elapsed = Math.min(50, now - previous);
      previous = now;
      setAngle((value) => {
        const next = value + (SPEED * elapsed) / 1000;
        return next > 180 ? next - 360 : next;
      });
      request = requestAnimationFrame(step);
    });
    return () => cancelAnimationFrame(request);
  }, [playing]);

  const moveTo = useCallback((value: number) => {
    setPlaying(false);
    setAngle(value);
  }, []);

  const toggle = useCallback((key: string) => {
    setHidden((current) => {
      const next = new Set(current);
      if (!next.delete(key)) next.add(key);
      return next;
    });
  }, []);

  if (error) {
    return <p className="p-8">The results could not be loaded ({error}). Reload to try again.</p>;
  }

  const frame = scan ? nearestFrame(scan.angles, angle) : 0;
  const entry = index?.molecules.find((m) => m.molecule === selected);

  return (
    <>
      <header className="mx-auto max-w-310 px-4 pt-6 pb-5 sm:px-8 sm:pt-9">
        <h1 className="max-w-4xl text-[clamp(1.75rem,4.4vw,3rem)] leading-[1.06] font-bold">
          On heavily strained molecules, AIMNet2 and MACE-OFF23 stay about 2 kcal/mol from the
          reference on average. GFN2-xTB is off by 15.
        </h1>
        <p className="mt-3 max-w-2xl text-base leading-relaxed text-muted">
          Six fast ways to estimate the energy of a molecule, compared with coupled-cluster
          reference energies. Turn a bond to see how closely each one follows the reference. These
          twists are gentle, up to 22 kcal/mol; the chart further down covers heavy strain.
        </p>
      </header>

      <main>
        <section ref={stage} className="mx-auto grid max-w-310 lg:grid-cols-[2fr_3fr] lg:px-8" aria-label="Torsion explorer">
          <div className="flex flex-col bg-stage lg:rounded-l-xl lg:overflow-hidden">
            <div className="h-[42vh] min-h-64 lg:h-auto lg:flex-1">
              <MoleculeViewer
                scan={scan}
                angle={angle}
                label={`3D structure of ${entry?.smiles ?? "the molecule"}, with a glow on strained atoms`}
              />
            </div>
            <p className="flex items-center gap-2 bg-stage px-4 pb-1 text-sm text-[#b4bfd1] sm:px-6">
              <span className="size-4 flex-none rounded-full bg-radial from-strain to-transparent" />
              Glow marks strained atoms
            </p>
            <TorsionSlider
              angle={angle}
              playing={playing}
              onChange={moveTo}
              onTogglePlay={() => setPlaying((value) => !value)}
            />
          </div>
          <div className="min-w-0 border-rule px-4 pt-5 pb-3 sm:px-8 lg:rounded-r-xl lg:border lg:border-l-0 lg:px-6">
            <EnergyPlot
              scan={scan}
              methods={index?.methods ?? []}
              hidden={hidden}
              focus={focus}
              angle={angle}
              frame={frame}
              onChange={moveTo}
            />
            <Readout
              scan={scan}
              methods={index?.methods ?? []}
              hidden={hidden}
              frame={frame}
              angle={angle}
              onToggle={toggle}
              onFocus={setFocus}
            />
            <p className="pt-2 text-sm text-muted">
              Energies in kcal/mol. Point at a method to pick out its line, or select it to hide it.
            </p>
          </div>
        </section>

        {index && (
          <>
            <section className="mx-auto max-w-310 px-4 pt-12 sm:px-8">
              <h2 className="mb-5 text-2xl font-bold sm:text-3xl">Try another molecule</h2>
              <MoleculePicker
                molecules={index.molecules}
                selected={selected}
                onSelect={(id) => {
                  setSelected(id);
                  stage.current?.scrollIntoView({
                    behavior: reducedMotion ? "auto" : "smooth",
                    block: "nearest",
                  });
                }}
              />
            </section>

            <section className="mx-auto grid max-w-310 gap-10 px-4 pt-16 sm:px-8 lg:grid-cols-[3fr_2fr]">
              <div className="min-w-0">
                <h2 className="text-2xl font-bold sm:text-3xl">Error grows with strain, but more slowly than strain does</h2>
                <p className="mt-2 mb-4 max-w-xl leading-relaxed text-muted">
                  The left side is 500 fragments with one bond twisted (TorsionNet-500). The right
                  side is three molecules bent far out of shape (Wiggle150). Disagreement inside the
                  AIMNet2 and ANI-2x ensembles was no useful warning on the right side: its rank
                  correlation with the error was about 0.1.
                </p>
                <TrustMap index={index} />
              </div>
              <div className="min-w-0">
                <h2 className="text-2xl font-bold sm:text-3xl">Strain changes the ranking</h2>
                <p className="mt-2 mb-4 leading-relaxed text-muted">
                  GFN2-xTB is third on gentle twists and fifth on highly strained shapes. It
                  underestimates the strain of all 148 strained Wiggle150 shapes, by 14% on average.
                </p>
                <ResultsTable index={index} />
              </div>
            </section>
          </>
        )}
      </main>

      <footer className="mx-auto max-w-310 px-4 pt-14 pb-12 text-sm leading-relaxed text-muted sm:px-8">
        <p className="max-w-3xl">
          Reference energies are {index?.referenceLevel ?? "DLPNO-CCSD(T)/CBS"}. Every curve was
          computed in advance on a 15 degree grid; the molecule is interpolated between grid points
          for display. The glow is an estimate from bond lengths, angles and dihedrals, and
          does not include contacts between atoms that are not bonded. Times are for one energy of
          a 30 to 41 atom molecule on a laptop CPU.
        </p>
        <p className="mt-3 max-w-3xl">
          Data: <a className="underline" href="https://doi.org/10.1021/acs.jcim.1c01346">TorsionNet-500</a>{" "}
          and <a className="underline" href="https://doi.org/10.1021/acs.jctc.5c00015">Wiggle150</a>.
          Results derived from Wiggle150 are under{" "}
          <a className="underline" href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a>.
          MACE-OFF23 is used under its academic, non-commercial licence.
        </p>
        <p className="mt-3">
          <a className="text-ink underline underline-offset-4" href={REPOSITORY}>
            Code, data sources and full results
          </a>
        </p>
      </footer>
    </>
  );
}
