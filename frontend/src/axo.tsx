// Axo, the axolotl from the logo. Axo is the student: curious, kind, and has never read the book.

export type Mood = "hello" | "curious" | "listening" | "thinking" | "reading" | "happy" | "asleep";

const GILLS = [-42, -12, 18]; // degrees above and below level, for the right side

function Gills({ side }: { side: 1 | -1 }) {
  return (
    <g transform={side === -1 ? "translate(200 0) scale(-1 1)" : undefined}>
      {GILLS.map((angle, n) => (
        <g key={angle} transform={`rotate(${angle} 140 94)`}>
          <g className="gill" style={{ animationDelay: `${n * -0.7}s` }}>
            <rect x="126" y="83" width="62" height="22" rx="11" />
          </g>
        </g>
      ))}
    </g>
  );
}

const arc = (x: number, up: boolean) => `M${x - 7} ${up ? 107 : 103}q7 ${up ? -9 : 8} 14 0`;

function Face({ mood }: { mood: Mood }) {
  const up = mood === "thinking" ? -4 : mood === "reading" ? 4 : 0;
  return (
    <>
      {mood === "happy" || mood === "asleep"
        ? <><path className="pen" d={arc(78, mood === "happy")} /><path className="pen" d={arc(122, mood === "happy")} /></>
        : <g className="eyes" transform={`translate(${mood === "thinking" ? 3 : 0} ${up})`}><ellipse className="eye" cx="78" cy="104" rx="6" ry="7" /><ellipse className="eye" cx="122" cy="104" rx="6" ry="7" /></g>}
      <ellipse className="cheek" cx="64" cy="118" rx="7" ry="4.5" /><ellipse className="cheek" cx="136" cy="118" rx="7" ry="4.5" />
      {mood === "happy" ? <path className="smile" d="M89 115h22c0 8-5 13-11 13s-11-5-11-13z" />
        : mood === "curious" || mood === "thinking" ? <ellipse className="pen" cx="100" cy="120" rx="4.5" ry="4" />
        : mood === "asleep" ? <path className="pen" d="M95 120h10" />
        : <path className="pen" d="M90 116q10 9 20 0" />}
    </>
  );
}

export function Axo({ mood = "hello", size = 160, level = 0 }: { mood?: Mood; size?: number; level?: number }) {
  return (
    <svg className={`axo ${mood}`} viewBox="0 0 200 172" width={size} height={size * 0.86} aria-hidden="true" style={{ "--voice": level } as React.CSSProperties}>
      <g className="body">
        <Gills side={-1} /><Gills side={1} />
        <path className="skin" d="M66 168c0-22 14-34 34-34s34 12 34 34z" />
        <ellipse className="skin" cx="100" cy="100" rx="56" ry="43" />
        <Face mood={mood} />
        {mood === "listening" && <g className="phones"><path d="M46 92C46 26 154 26 154 92" /><rect x="34" y="82" width="20" height="36" rx="10" /><rect x="146" y="82" width="20" height="36" rx="10" /></g>}
        {mood === "reading" && <g className="book"><path d="M100 142c-14-10-32-12-52-10v36c20-2 38 0 52 4 14-4 32-6 52-4v-36c-20-2-38 0-52 10z" /><path className="pen" d="M100 142v28M60 143c10 0 19 1 28 5M112 148c9-4 18-5 28-5" /></g>}
        {(mood === "hello" || mood === "happy") && <path className="skin arm" d="M132 150c10-2 20-12 24-22 3-7 12-4 11 3-2 14-15 30-31 34z" />}
      </g>
      {mood === "thinking" && <g className="dots"><circle cx="150" cy="34" r="5" /><circle cx="168" cy="24" r="6.5" /><circle cx="188" cy="12" r="8" /></g>}
      {mood === "asleep" && <g className="pen zzz"><path d="M152 40h12l-12 14h12M172 16h15l-15 17h15" /></g>}
    </svg>
  );
}
