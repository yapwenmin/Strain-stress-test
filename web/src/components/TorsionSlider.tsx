interface Props {
  angle: number;
  playing: boolean;
  onChange: (angle: number) => void;
  onTogglePlay: () => void;
}

/** Dihedral angle control with a play button that sweeps the full turn. */
export function TorsionSlider({ angle, playing, onChange, onTogglePlay }: Props) {
  const rounded = Math.round(angle);
  return (
    <div className="flex items-center gap-4 bg-stage px-4 pb-4 text-[#e7ecf4] sm:px-6">
      <button
        type="button"
        onClick={onTogglePlay}
        className="h-11 w-18 flex-none rounded-md bg-strain font-semibold text-[#1b1305]"
      >
        {playing ? "Pause" : "Play"}
      </button>
      <label className="min-w-0 flex-1">
        <span className="sr-only">Dihedral angle in degrees</span>
        <input
          id="dihedral"
          type="range"
          className="torsion"
          min={-180}
          max={180}
          step={1}
          value={rounded}
          aria-valuetext={`${rounded} degrees`}
          onChange={(event) => onChange(Number(event.target.value))}
        />
      </label>
      <output htmlFor="dihedral" className="w-16 flex-none text-right text-xl font-semibold tabular-nums">
        {rounded}°
      </output>
    </div>
  );
}
