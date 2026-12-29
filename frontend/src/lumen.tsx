// Lumen, a firefly seen from above: a small light for the part of a page you can't see. The lamp is the highlighter's yellow, because it only ever lights up the page.

export type Glow = "ready" | "looking" | "lit" | "dim";

const Wing = ({ side }: { side: 1 | -1 }) => (
  <g transform={side === -1 ? "translate(200 0) scale(-1 1)" : undefined}><g className="wing">
    <path className="glass" d="M105 74c29-2 71 22 83 60 3 11-7 18-18 13-30-13-58-34-68-62z" /><path className="vein" d="M116 88c22 10 42 26 56 46" />
  </g></g>
);

export function Lumen({ glow = "ready", size = 120 }: { glow?: Glow; size?: number }) {
  return (
    <svg className={`lumen ${glow}`} viewBox="0 0 200 184" width={size} height={size * 0.92} aria-hidden="true">
      <g transform="rotate(32 100 92)">
        <circle className="halo" cx="100" cy="142" r="54" /><circle className="halo near" cx="100" cy="142" r="36" />
        <Wing side={-1} /><Wing side={1} />
        <path className="lamp" d="M80 112h40c5 30-4 62-20 62s-25-32-20-62z" /><path className="line" d="M79 131h42M82 150h36" />
        <path className="waist" d="M80 78h40l1 36H79z" />
        <path className="shield" d="M72 82c0-22 11-36 28-36s28 14 28 36c-18 9-38 9-56 0z" /><path className="line" d="M100 48v38" />
        <path className="head" d="M86 48c0-11 6-18 14-18s14 7 14 18z" /><path className="feeler" d="M92 32C88 14 76 6 60 6M108 32c4-18 16-26 32-26" />
      </g>
    </svg>
  );
}
