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
  `services` is used, so the skeleton in `build_plan.md` §1 would not deploy. Deployed and working.

### Not done

- Blob uploads are untested; only the token is configured.
- No human voice recordings or real phone photos yet.

## 25 Dec 2026: Phase 1.1, first Vercel Preview

`/api/v1/health` returns 200 with `db: ok` over HTTPS. `db_ms` times one `SELECT 1`, which costs two round trips
because psycopg opens a transaction first. 4 or 5 requests per region.

| API region | `db_ms` |
|---|---|
| Frankfurt `fra1` | 4–5 |
| Washington `iad1` (Vercel default) | 183–184 |
| Mumbai `bom1` | 240 |
| Singapore `sin1` | 323–324 |

Neon is therefore in Frankfurt, so the API runs in `fra1`. Total time seen from India: 1.7 s on the first request, then 0.26–0.82 s.

- With Vercel `services`, `regions` inside a service's `functions` was ignored without a warning. The top-level key works.
- The frontend service needs its own rewrite to `/index.html`, or refreshing `/today` returns 404.

## 25 Dec 2026: Phase 1.2, core and spending caps

- 124 backend tests pass from an empty schema on real Neon Postgres: about 42 s with 8 workers, 71 s with 5.
- First live call through the app's own gateway (`scripts/ping_gateway.py`): `sarvam-105b`, HTTP 200, 486 ms, 23 tokens,
  ₹0.00026, with its row in `api_calls`. One call, so no median.
- Spend is reserved before each call and corrected after it. Five simultaneous calls against a cap with room for two
  reached the network exactly twice.
- Verdict thresholds are still the spec's starting guesses. They get tuned in Phase 3.1.
- Blob storage is only tested with a fake: there is no local token.
