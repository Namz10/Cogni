// Jugnu, a firefly: a small light for the part of a page you can't see. Its lamp is the highlighter's yellow, because it only ever lights up the page.

export type Glow = "ready" | "looking" | "lit" | "dim";

const Wing = ({ side }: { side: 1 | -1 }) => (
  <g transform={side === -1 ? "translate(200 0) scale(-1 1)" : undefined}><path className="wing" d="M120 88c22-34 62-40 70-16s-22 48-68 40z" /></g>
);

export function Jugnu({ glow = "ready", size = 120 }: { glow?: Glow; size?: number }) {
  return (
    <svg className={`jugnu ${glow}`} viewBox="0 0 200 184" width={size} height={size * 0.92} aria-hidden="true">
      <circle className="halo" cx="100" cy="132" r="50" />
      <g className="fly">
        <Wing side={-1} /><Wing side={1} />
        <path className="lamp" d="M72 108c-6 40 10 66 28 66s34-26 28-66z" />
        <path className="line" d="M71 126q29 12 58 0M74 146q26 11 52 0" />
        <path className="line feeler" d="M84 38q-4-18-20-22M116 38q4-18 20-22" /><circle className="tip" cx="62" cy="16" r="5" /><circle className="tip" cx="138" cy="16" r="5" />
        <ellipse className="skin" cx="100" cy="72" rx="42" ry="37" />
        <g className="eyes" transform={glow === "looking" ? "translate(0 5)" : undefined}><ellipse className="eye" cx="85" cy="70" rx="5.5" ry="6.5" /><ellipse className="eye" cx="115" cy="70" rx="5.5" ry="6.5" /></g>
        <ellipse className="cheek" cx="73" cy="82" rx="6" ry="4" /><ellipse className="cheek" cx="127" cy="82" rx="6" ry="4" />
        {glow === "looking" ? <ellipse className="line" cx="100" cy="87" rx="4" ry="3.5" /> : glow === "dim" ? <path className="line" d="M93 87h14" /> : <path className="line" d="M91 84q9 9 18 0" />}
      </g>
    </svg>
  );
}
