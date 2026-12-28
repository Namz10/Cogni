// Tembo, an elephant, because an elephant never forgets. The name is Swahili for elephant. Tembo lives in the memory check.

export type Mind = "hello" | "listening" | "thinking" | "proud";

// The head with its trunk: hanging, or lifted, which is what an elephant does when it's glad.
const HEAD = {
  down: "M80 128c-1 10-5 17-12 24-8 9-10 14-19 21-10 8-27 7-31-3-3-8 4-14 11-11 7 2 12-3 10-11-4-16-17-32-17-62C22 50 44 26 78 26c32 0 52 24 52 56s-20 52-46 52c-2 0-3-3-4-6z",
  up: "M80 128C58 136 24 128 16 96 12 78 18 58 30 46c8-8 20 2 14 12-10 16-10 32 4 38 0-40 20-70 52-70 30 0 50 22 50 54s-20 54-46 54c-10 0-18-2-24-6z",
};

export function Tembo({ mind = "hello", size = 120 }: { mind?: Mind; size?: number }) {
  const glad = mind === "proud" || mind === "hello";
  return (
    <svg className={`tembo ${mind}`} viewBox="0 0 200 184" width={size} height={size * 0.92} aria-hidden="true">
      <g className="body">
        <path className="line" d="M190 88c8 8 7 22 1 34" />
        <path className="hide" d="M98 176V96c4-34 28-48 50-48 28 0 44 22 44 52v76h-32v-36h-30v36z" />
        <g className="face">
          <path className="skin" d={glad ? HEAD.up : HEAD.down} />
          <path className="tusk" d={glad ? "M78 128c-6 14-18 20-32 16 4-6 8-10 12-18z" : "M80 126c-1 14-9 22-22 23 1-7 1-13 2-22z"} />
          {mind === "proud" ? <path className="line" d="M64 86q8-8 16 0" />
            : <g transform={mind === "thinking" ? "translate(-2 -5)" : undefined}><circle className="eye" cx="72" cy="85" r="6" /><path className="line brow" d="M62 71q9-6 18-1" /></g>}
          <g className="ear"><path className="flap" d="M96 48c34-16 70 4 70 42 0 32-24 52-48 44-16-6-26-38-22-86z" /><path className="inner" d="M108 60c22-8 44 6 44 30 0 22-16 34-30 30-10-6-16-28-14-60z" /></g>
        </g>
      </g>
      {mind === "thinking" && <g className="dots"><circle cx="40" cy="22" r="5" /><circle cx="22" cy="12" r="6.5" /><circle cx="2" cy="0" r="8" /></g>}
    </svg>
  );
}
