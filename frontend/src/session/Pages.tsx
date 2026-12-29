import { useEffect, useRef, useState } from "react";
import type { Status } from "../lib/api";
import { useAction } from "../lib/hooks";
import { shrink } from "../lib/photos";
import { Failure, Field, Icon } from "../ui";

const MAX = 6;
const REASONS = { blurred: "was blurred", dark: "was too dark", cut_off: "was cut off", no_text: "had no text I could read" };
interface Shot { image: Blob; url: string; page: number }

interface Props {
  from: number; to: number; retake?: Status["retake_request"]; anyPage?: boolean; keeps?: string;
  send: (files: Blob[], pageNos: number[], pdfPages?: number[]) => Promise<unknown>;
}

/** Photos or a PDF of the reader's own pages. With `anyPage`, they say which pages these are; otherwise the pages were logged already. */
export function Pages({ from, to, retake, anyPage = false, keeps = "the page text when you finish", send: onSend }: Props) {
  const [shots, setShots] = useState<Shot[]>([]);
  const [pdf, setPdf] = useState<File>();
  const [first, setFirst] = useState(1);
  const [printed, setPrinted] = useState(from);
  const [count, setCount] = useState(Math.min(MAX, to - from + 1));
  const [left, setLeft] = useState(0); // photos there was no room for
  const { busy, error, run } = useAction();
  const urls = useRef<string[]>([]);
  useEffect(() => () => urls.current.forEach(URL.revokeObjectURL), []);

  const choose = (files: FileList | null) => run(async () => {
    const picked = [...(files ?? [])];
    const document = picked.find((f) => f.type === "application/pdf");
    if (document) {
      if (document.size > 4_000_000) throw new Error("That PDF is over 4 MB. Take photos of the pages instead.");
      setShots([]);
      setLeft(0);
      return setPdf(document);
    }
    const room = picked.slice(0, MAX - shots.length);
    const images = await Promise.all(room.map(shrink));
    const next = retake ? retake.page_no : Math.max(from - 1, ...shots.map((s) => s.page)) + 1;
    setPdf(undefined);
    setShots([...shots, ...images.map((image, i) => {
      const url = URL.createObjectURL(image);
      urls.current.push(url);
      return { image, url, page: Math.min(to, next + i) };
    })]);
    setLeft(picked.length - room.length);
  });

  const send = () => run(async () => {
    const pages = pdf ? Array.from({ length: count }, (_, i) => (anyPage ? printed : from) + i) : shots.map((s) => s.page);
    if (new Set(pages).size < pages.length) throw new Error("Two photos have the same page number. Each needs its own.");
    if (pages.some((p) => !(p >= (anyPage ? 1 : from) && p <= to))) throw new Error(anyPage ? "Give the page number printed on each page." : `You logged pages ${from} to ${to}. Use page numbers in that range.`);
    await onSend(pdf ? [pdf] : shots.map((s) => s.image), pages, pdf && pages.map((_, i) => first + i));
    setShots([]);
    setPdf(undefined);
  });

  return (
    <div className="stack wide">
      {retake && <p><strong>Page {retake.page_no} {REASONS[retake.reason]}.</strong> Take it again?</p>}
      <div className="row">
        <span className="button pick"><Icon name="camera" />Take a photo
          <input type="file" accept="image/*" capture="environment" aria-label="Take a photo of a page" disabled={busy} onChange={(e) => { void choose(e.target.files); e.target.value = ""; }} /></span>
        <span className="button pick">Choose photos or a PDF
          <input type="file" accept="image/*,application/pdf" multiple aria-label="Choose page photos or a PDF" disabled={busy} onChange={(e) => { void choose(e.target.files); e.target.value = ""; }} /></span>
      </div>
      {shots.length > 0 && (
        <ul className="row" style={{ alignItems: "end" }}>
          {shots.map((s, i) => (
            <li key={s.url} className="field">
              <img src={s.url} alt={`Photo ${i + 1}`} style={{ height: "9rem", maxWidth: "100%", objectFit: "contain", objectPosition: "left", borderRadius: 12 }} />
              <Field label="Printed page"><input className="pages" type="number" inputMode="numeric" min={anyPage ? 1 : from} max={to} value={s.page || ""}
                onChange={(e) => setShots(shots.map((x) => (x === s ? { ...s, page: e.target.valueAsNumber } : x)))} /></Field>
              <button type="button" className="quiet" onClick={() => setShots(shots.filter((x) => x !== s))}>Remove</button>
            </li>
          ))}
        </ul>
      )}
      {pdf && (
        <div className="row">
          <Field label="First page inside the PDF"><input className="pages" type="number" inputMode="numeric" min={1} value={first || ""} onChange={(e) => setFirst(e.target.valueAsNumber)} /></Field>
          {anyPage && <Field label="Page number printed on it"><input className="pages" type="number" inputMode="numeric" min={1} max={to} value={printed || ""} onChange={(e) => setPrinted(e.target.valueAsNumber)} /></Field>}
          <Field label="How many pages"><input className="pages" type="number" inputMode="numeric" min={1} max={Math.min(MAX, to - from + 1)} value={count || ""} onChange={(e) => setCount(e.target.valueAsNumber)} /></Field>
        </div>
      )}
      {(shots.length > 0 || pdf) && <button type="button" className="primary" style={{ justifySelf: "start" }} disabled={busy} onClick={send}>{busy ? "Sending…" : "Use these pages"}</button>}
      {left > 0 && <p role="status"><strong>{MAX} pages at a time.</strong> {left === 1 ? "The last photo was" : `The last ${left} photos were`} left out.</p>}
      <Failure message={error} />
      <p className="hint">Up to {MAX} pages. Sarvam reads them for Cogni under its own data terms. Cogni deletes its copy of the photos once they are read, and {keeps}.</p>
    </div>
  );
}
