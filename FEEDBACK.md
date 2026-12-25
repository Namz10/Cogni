# Sarvam feedback log

Notes from building Cogni, kept as we go. Each item was reproduced with a script in `scripts/`; raw output is in `eval/spikes/`.
Tested 25 December 2026 with `sarvamai` 0.1.52 (the latest on PyPI that day).

## What worked well

- **Prism is excellent.** It labelled Hindi-English retellings correctly against an English quote, separated a true claim (0.95) from its negation (0.04), and answered in about 65 ms for a fraction of a paisa. Calibrated probabilities are what our grading needs.
- **`saaras:v4` `codemix`** kept English words in Latin script and Hindi in Devanagari exactly as documented, and `unknown` language detection worked in English, Hindi, Malayalam and Odia.
- **`get_results()` on Document AI** returns page blocks directly, with no ZIP to unpack.
- **Helpful TTS errors.** A wrong speaker name returns the list of valid ones.
- **Docs as Markdown** (`.md` on any URL, plus `llms.txt`) made checking facts quick.

## Bugs and surprises

1. **`sarvam-105b-conversations` with strict `json_schema` returned no valid JSON in 12 of 12 calls** (`max_tokens=300`). In the outputs we inspected, the model wrote the first fields correctly, then emitted newlines and spaces until the token limit (`finish_reason: "length"`). Describing the JSON in the prompt as well, or using a forced tool call, fixed it (12/12). Repro: `scripts/spike_conversations.py`.
2. **`sarvam-105b` with `reasoning_effort="low"` often never calls the tool.** On a one-page extraction with `tool_choice: "auto"`, 2 of 4 calls made no tool call, and in one earlier run all 3,000 output tokens went to reasoning. With `"none"`, 4 of 4 worked and ran roughly 10 times faster. Repro: `scripts/spike_chat.py`.

## Docs that don't match behaviour

1. **Turning reasoning off on `sarvam-105b`.** The chat page says to pass `reasoning_effort=None` in Python. That still produced reasoning (75–87 completion tokens for a one-word answer). The string `"none"` works, but the page lists only low, medium and high.
2. **Calling `get_results()` early.** The Parse response page says it returns `409` before the job finishes. Called straight after submitting, it raised no error in our runs.
3. **Voices ahead of the SDK.** The voices page refers to `sarvamai` 0.1.53, which was not on PyPI when we checked.

## Wishes

- A cheap "is this photo readable?" check before paying for a full parse.
- A documented typical processing time for short Parse jobs. Ours took about 5.6 s, which matters for a phone UI.
