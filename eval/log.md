# Eval log

Append-only. Every number here comes from a committed script or a file in `eval/spikes/`.

## 25 Dec 2026: Phase 1.1, live Sarvam spikes

`sarvamai` 0.1.52, Python 3.12, one Windows laptop in India. ₹ figures are computed from published
pay-as-you-go prices, not read from the dashboard. Inputs are typeset pages and synthetic speech,
**not** phone photos or human recordings, so accuracy here is an upper bound.

| Spike | Result | Latency | Est. ₹ |
|---|---|---|---|
| `doc_ai.parse`, 2-page English PDF | 100% character similarity on both pages | 5.7 s submit to done | 1.00 |
| `doc_ai.parse`, 1 Hindi image | 100% character similarity | 5.6 s | 0.50 |
| `saaras:v4` `codemix`, 12.2 s clip | Mixed Latin and Devanagari output; `unknown` detected `hi-IN` | 0.6–0.8 s | 0.10 |
| `sarvam-prism` choice + noul | 3/3 labels correct; true claim 0.95, flipped claim 0.04, Hindi claim 0.98 | 62–78 ms warm, 320 ms first | 0.003 for 6 calls |
| `sarvam-105b` tools, effort `none` | 4/4 called a tool, parallel calls work | 0.6–0.7 s | – |
| `sarvam-105b` tools, effort `low` | 2/4 called a tool | 4.7–11.1 s | – |
| `sarvam-105b-conversations`, forced tool | 12/12 valid JSON | 235 ms median turn | – |
| `sarvam-105b-conversations`, strict `json_schema` | 0/12 valid JSON | – | – |
| `bulbul:v4-flash` | `en`, code-mix, `ml-IN`, `od-IN` all work | 0.3–1.4 s | 0.002/char |
| `bulbul:v3` | `ml-IN`, `od-IN` work | 0.5 s | 0.003/char |

Keyterms made **no difference** on the synthetic clip, because the transcript was already perfect without them.
N5 is therefore unproven until real recordings are tested in Phase 2.1.

### Decisions

- **Document AI output:** use `get_results()`. It returns per-page blocks in about 25 ms with no ZIP handling (ZIP: about 120 ms).
- **Document AI model:** do not send `model`. `sarvam-vision` returns 400; the default is `sarvam-vision-v1`.
- **Archivist:** `reasoning_effort="none"` with tools, not `low`. See the table.
- **Student:** forced tool call, not `response_format`.
- **Audio:** record 16 kHz mono WAV with `AudioWorklet`; fall back to `MediaRecorder`, sending WebM or MP4 as is. All three gave
  the same transcript in desktop Chromium 156. Not yet tried with a real microphone, on Android or on iPhone.
- **`vercel.json`:** `maxDuration` sits inside the backend service. Vercel rejects a top-level `functions` key when
  `services` is used, so the skeleton in `build_plan.md` §1 would not deploy. Checked against the docs, not yet deployed.

### Not done

- No live deployment, Neon connection or Blob token yet.
- No human voice recordings or real phone photos yet.
