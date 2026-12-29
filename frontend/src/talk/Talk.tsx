import { useCallback, useEffect, useRef, useState } from "react";
import { Axo, type Mood } from "../axo";
import { type Talk as TalkData, type TalkTurn, api } from "../lib/api";
import { useLoad } from "../lib/hooks";
import { Link } from "../lib/router";
import { Bones, Failure, Icon, Page } from "../ui";
import { type Phase, Talker, type View } from "./talker";

const MOOD: Record<Phase, Mood> = { off: "curious", starting: "curious", listening: "listening", thinking: "thinking", speaking: "talking" };

export function Talk({ id }: { id: string }) {
  const { data, error, reload } = useLoad(useCallback(() => api.talk(id), [id])); // opening the page also wakes the server up
  return data ? <Conversation key={id} talk={data} />
    : <Page title="Talk to Axo" before={<Top />}><Failure message={error} retry={reload} />{!error && <Bones label="Finding Axo." heights={["24rem"]} />}</Page>;
}

const Top = ({ children }: { children?: React.ReactNode }) => (
  <div className="talk-top"><Link to="/" className="button round quiet" aria-label="Leave. The talk is saved." style={{ margin: 0 }}><Icon name="close" /></Link>{children}</div>
);

function Conversation({ talk }: { talk: TalkData }) {
  const talker = useRef<Talker | null>(null);
  const [view, setView] = useState<View>();
  const [typing, setTyping] = useState(false);
  const [first] = useState(talk); // the talk as it was when this page opened: from here on the talker keeps it
  useEffect(() => {
    const t = talker.current = new Talker(first.id, first.turns, setView);
    return () => t.close();
  }, [first]);
  if (!view) return null;
  const { phase, turns, saying, talking, muted } = view;
  const t = talker.current!;
  const now = turns.at(-1);
  const on = phase !== "off" && phase !== "starting";
  const status = phase === "listening" ? (talking ? "Listening…" : now ? "Your turn." : "I'm listening. Go ahead.")
    : phase === "thinking" ? "Axo is thinking." : phase === "speaking" ? "Axo is talking." : phase === "starting" ? "Opening the microphone…" : "";
  return (
    <Page title={now ? "You and Axo" : "Tell Axo what you've been reading"} before={<Top>
      <cite>{talk.title}</cite>
      <button type="button" className="round quiet" style={{ margin: 0 }} aria-pressed={muted} aria-label="Mute Axo's voice" onClick={t.mute}><Icon name={muted ? "silent" : "sound"} /></button></Top>}>
      <section className="field-card stage">
        <div className="said" role="log" aria-label="The conversation">
          {now ? <Exchange turn={now} /> : phase === "off" && <p className="reading">You go first. Any language, or two at once. Axo hasn't read it and won't check anything.</p>}
          {saying && <p className="mine">{saying}</p>}
        </div>
        {now?.reply?.includes(HELPLINE) && <Helplines />}
        <Axo mood={MOOD[phase]} size={170} level={phase === "listening" ? Math.min(1, Math.sqrt(view.level) * 2.2) : 0} />
        <p className="turn-status" role="status">{status}</p>
        {typing && phase !== "listening" ? <TypeBox busy={phase === "starting" || phase === "thinking"} onSay={t.type} onSpeak={() => { setTyping(false); void t.begin(); }} /> : <>
          {phase === "listening" ? <button type="button" className="primary big" onClick={() => void t.finish()}><Icon name="check" />Done</button>
            : phase === "speaking" ? <button type="button" className="primary big" onClick={t.interrupt}><Icon name="stop" />Cut in</button>
            : phase === "thinking" ? <button type="button" className="primary big" disabled>One moment</button>
            : <button type="button" className="mic" aria-label={now ? "Carry on talking" : "Start talking"} disabled={phase === "starting"} onClick={() => void t.begin()}><Icon name="mic" /></button>}
          {phase === "off" && <p className="small">Tap once, then just talk. When you stop, Axo answers.</p>}
          <div className="row">
            <button type="button" className="quiet" disabled={phase === "thinking"} onClick={() => { t.pause(); setTyping(true); }}>Type instead</button>
            {on && <button type="button" className="quiet" onClick={t.pause}>Take a break</button>}
          </div>
        </>}
        {view.note && <p className="small" role="status">{view.note}</p>}
        <Failure message={view.error} retry={view.retry} />
      </section>
      {turns.length > 1 && <details><summary>Earlier in this talk</summary><div className="said earlier">{turns.slice(0, -1).map((x) => <Exchange key={x.n} turn={x} />)}</div></details>}
    </Page>
  );
}

const HELPLINE = "14416"; // the same as in backend/app/agents/axo.py, which says it when someone may be in danger
const Helplines = () => (
  <div className="card helplines"><a className="button primary big" href={`tel:${HELPLINE}`}>Call {HELPLINE}</a><a className="button big" href="tel:112">Emergency: 112</a>
    <p className="small">{HELPLINE} is Tele-MANAS, India's mental health line. Free, day and night, in about twenty languages. Outside India, call your local emergency number.</p></div>
);

const Exchange = ({ turn }: { turn: TalkTurn }) => (
  <><p className="mine"><span className="sr">You said: </span>{turn.said}</p>{turn.reply !== null && <p className="axos" key={turn.n}><span className="sr">Axo said: </span>{turn.reply}</p>}</>
);

function TypeBox({ busy, onSay, onSpeak }: { busy: boolean; onSay: (text: string) => void; onSpeak: () => void }) {
  const [text, setText] = useState("");
  const say = () => { if (text.trim()) { onSay(text.trim()); setText(""); } };
  return (
    <form className="stack wide typebox" onSubmit={(e) => { e.preventDefault(); say(); }}>
      <label className="field"><span className="sr">Say something to Axo</span>
        <textarea autoFocus rows={2} maxLength={4000} style={{ minHeight: "4.5rem" }} placeholder="Type here, then press Enter" value={text} onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); say(); } }} /></label>
      <div className="row"><button className="primary big" disabled={busy || !text.trim()}>Say it</button><button type="button" className="quiet" onClick={onSpeak}>Speak instead</button></div>
    </form>
  );
}
