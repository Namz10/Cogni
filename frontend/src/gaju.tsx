// Gaju, a baby elephant, because an elephant never forgets. The thread on its trunk is the knot people tie to remember something. Gaju lives in the memory check.

export type Mind = "hello" | "listening" | "thinking" | "proud";

const Ear = ({ side }: { side: 1 | -1 }) => (
  <g transform={side === -1 ? "translate(200 0) scale(-1 1)" : undefined}><g className="ear">
    <path className="skin" d="M136 56c18-30 56-24 58 14 2 34-24 58-54 42z" /><path className="inner" d="M148 66c10-14 32-12 33 8 1 20-14 33-32 26z" />
  </g></g>
);

// The trunk, and the knot on it: hanging down, or held up high to the side.
const TRUNK = { down: "M100 94C100 124 98 146 116 152C130 156 140 146 138 134", up: "M100 92C98 126 112 146 138 142C162 138 172 118 170 96" };
const KNOT = { down: "translate(0 0)", up: "translate(38 24) rotate(-62 100 114)" };

export function Gaju({ mind = "hello", size = 120 }: { mind?: Mind; size?: number }) {
  const held = mind === "proud" || mind === "hello" ? "up" : "down", trunk = TRUNK[held];
  const eyes = mind === "thinking" ? "translate(3 -5)" : undefined;
  return (
    <svg className={`gaju ${mind}`} viewBox="0 0 200 184" width={size} height={size * 0.92} aria-hidden="true">
      <g className="body">
        <path className="skin" d="M58 180c0-28 16-44 42-44s42 16 42 44z" />
        <Ear side={-1} /><Ear side={1} />
        <path className="line" d="M92 26q-2-12-11-15M101 25q1-13 9-18" />
        <ellipse className="skin" cx="100" cy="74" rx="48" ry="46" />
        {mind === "proud"
          ? <><path className="line" d="M73 74q7-9 14 0M113 74q7-9 14 0" /></>
          : <g className="eyes" transform={eyes}><ellipse className="eye" cx="80" cy="72" rx="6" ry="7" /><ellipse className="eye" cx="120" cy="72" rx="6" ry="7" /></g>}
        <ellipse className="cheek" cx="67" cy="87" rx="7" ry="4.5" /><ellipse className="cheek" cx="133" cy="87" rx="7" ry="4.5" />
        <path className="line" d="M74 97q6 9 14 7" />
        <g className="trunk"><path className="trunk-edge" d={trunk} /><path className="trunk-skin" d={trunk} />
          <g className="knot" transform={KNOT[held]}><path d="M88 112q12 6 25 1" /><path d="M88 112l-11-6M88 112l-9 8" /></g></g>
      </g>
      {mind === "thinking" && <g className="dots"><circle cx="152" cy="26" r="5" /><circle cx="168" cy="16" r="6.5" /><circle cx="187" cy="5" r="8" /></g>}
    </svg>
  );
}
