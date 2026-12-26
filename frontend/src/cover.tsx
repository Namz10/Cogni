import type { ReactNode } from "react";

// Covers for the books that come with Cogni, drawn in the logo's style: flat colour, one thick outline.
const ART: Record<string, { cloth: string; art: ReactNode }> = {
  "speckled-band": { cloth: "indigo", art: <>
    <circle cx="148" cy="42" r="20" fill="#f7d65a" />
    <path d="M52 34h64v92H52zM84 34v92M52 80h64" fill="#8f9be0" />
    <path d="M150 74c-22 6-22 22 0 28s22 24 0 30-24 22-2 28 26-2 30-14" fill="none" stroke="#44265a" strokeWidth="18" />
    <path d="M150 74c-22 6-22 22 0 28s22 24 0 30-24 22-2 28 26-2 30-14" fill="none" stroke="#c6a9ec" strokeWidth="10" />
    <path d="M150 74c-22 6-22 22 0 28s22 24 0 30-24 22-2 28 26-2 30-14" fill="none" stroke="#44265a" strokeWidth="5" strokeDasharray="1 12" />
    <path d="M26 166h40v10H26zM38 140h16v26H38z" fill="#f5e2dc" /><path d="M46 140c-9-9-4-17 0-24 4 7 9 15 0 24z" fill="#f7a54a" /></> },
  kabuliwala: { cloth: "marigold", art: <>
    <path d="M44 178c0-34 20-50 46-50s46 16 46 50z" fill="#5a8f86" />
    <ellipse cx="90" cy="88" rx="27" ry="31" fill="#e8b896" /><path d="M63 92c2 40 52 40 54 0-8 10-14 8-27 8s-19 2-27-8z" fill="#44265a" />
    <path d="M56 72c-6-34 74-34 68 0-22-12-46-12-68 0z" fill="#fffaf2" /><path d="M66 54c14 2 34 8 50 16M112 44c-12 4-30 14-44 24" fill="none" />
    <path d="M80 82v3M101 82v3" /><circle cx="152" cy="138" r="17" fill="#f0c9ab" /><path d="M135 136c0-24 34-24 34 0-10-8-24-8-34 0z" fill="#44265a" />
    <path d="M134 178c0-16 8-23 18-23s18 7 18 23z" fill="#c4553f" /><path d="M147 139v2M157 139v2M149 147q3 3 6 0" fill="none" /></> },
  "bade-ghar-ki-beti": { cloth: "brick", art: <>
    <path d="M30 178V92c0-40 28-62 70-62s70 22 70 62v86z" fill="#f5e2dc" /><path d="M54 178V98c0-26 18-42 46-42s46 16 46 42v80z" fill="#44265a" />
    <path d="M66 134c-6 26 8 44 34 44s40-18 34-44z" fill="#e2a03f" /><path d="M64 124h72v12H64z" fill="#f7d65a" />
    <path d="M78 156c8 6 36 6 44 0" fill="none" /><path d="M88 108c-6-8 6-12 0-20M112 108c-6-8 6-12 0-20" fill="none" stroke="#f5e2dc" /></> },
  "meditations-2": { cloth: "teal", art: <>
    <circle cx="100" cy="104" r="42" fill="#f7d65a" /><path d="M100 40v12M54 58l9 9M146 58l-9 9M36 104h12M152 104h12" />
    <path d="M20 178v-40c24-14 44-14 80 0s56 14 80 0v40z" fill="#8fc2b4" /><path d="M20 156c24-14 44-14 80 0s56 14 80 0" fill="none" />
    <path d="M78 104c8-8 14-8 22 0s14 8 22 0" fill="none" /></> },
};
const CLOTHS = ["plum", "teal", "brick", "indigo", "marigold"];
const hash = (s: string) => [...s].reduce((n, c) => (n * 31 + c.codePointAt(0)!) >>> 0, 7);

const MOTIFS = [
  <g key="arches" fill="none">{[0, 1, 2].map((n) => <path key={n} d={`M${20 + n * 26} 178v-${50 - n * 14}a${80 - n * 26} ${80 - n * 26} 0 0 1 ${160 - n * 52} 0v${50 - n * 14}`} />)}</g>,
  <g key="waves" fill="none">{[70, 100, 130, 160].map((y) => <path key={y} d={`M10 ${y}q22-20 45 0t45 0 45 0 45 0`} />)}</g>,
  <g key="leaves" className="shape"><path d="M100 178V62" /><path d="M100 90c0-22 16-32 38-32 0 22-16 32-38 32zM100 116c0-22-16-32-38-32 0 22 16 32 38 32zM100 146c0-22 16-32 38-32 0 22-16 32-38 32z" /></g>,
  <g key="hills" className="shape"><circle cx="136" cy="76" r="20" /><path d="M10 178l54-74 38 48 24-28 64 54z" /></g>,
];

/** A book you can pick up. Library books have drawn covers; the reader's own get cloth and a motif chosen by the title. */
const SLUGS: Record<string, string> = { "The Speckled Band": "speckled-band", "The Cabuliwallah": "kabuliwala", "बड़े घर की बेटी": "bade-ghar-ki-beti", "Meditations, Book II": "meditations-2" };

export function Cover({ title, author, slug, small = false }: { title: string; author?: string | null; slug?: string | null; small?: boolean }) {
  const known = ART[slug ?? SLUGS[title] ?? ""];
  const n = hash(title);
  return (
    <span className={`cover ${known?.cloth ?? CLOTHS[n % CLOTHS.length]}${small ? " small" : ""}`} aria-hidden="true">
      <span className="cover-title">{title}</span>
      <svg viewBox="0 0 200 180" className={known ? "art" : "art motif"}>{known?.art ?? MOTIFS[(n >>> 4) % MOTIFS.length]}</svg>
      {!small && author && <span className="cover-author">{author}</span>}
    </span>
  );
}
