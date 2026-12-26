# Sarvam feedback log

Notes from building Cogni, kept as we go. Each item was reproduced with a script in `scripts/`; raw output is in `eval/spikes/`.
Tested 25 and 26 December 2026 with `sarvamai` 0.1.52 (the latest on PyPI that day).

## What worked well

- **Prism catches overreach.** Given only a quote, it refused ideas that added a conclusion the quote didn't state, which a text match can't see. In the app it takes about 60 ms.
- **Document AI submissions accept an `Idempotency-Key`**, so an interrupted upload can be sent again safely.
- **Prism is excellent.** It labelled Hindi-English retellings correctly against an English quote, separated a true claim (0.95) from its negation (0.04), and answered in about 65 ms for a fraction of a paisa. Calibrated probabilities are what our grading needs.
- **Prism beat a chat model at judging.** On 184 labelled pairs of ideas and retellings in English, Hindi and a mix, its top choice was right 171 times; `sarvam-105b` managed 161. More useful still, its scores mean something: above 0.9 it was right 98% of the time, below 0.5 only 45%.
- **Speech barely costs any accuracy.** The same retellings, spoken by Bulbul and written down by Saaras, were judged almost as well: 156 of 165 decided right, against 158 of 163. Synthetic voices, so real ones may do worse.
- **Prism reads option names, not just their descriptions.** With the same descriptions, changing the names of the options moved results from 17 of 19 decided answers right to 17 of 17. Worth a line in the docs.
- **Key terms work.** "Therien" came back as "Thalian" without them and correctly with them.
- **All ten Indian languages held up** through Translate, Bulbul, Saaras, Prism and the conversations model in our loop test.
- **`saaras:v4` `codemix`** kept English words in Latin script and Hindi in Devanagari exactly as documented, and `unknown` language detection worked in English, Hindi, Malayalam and Odia.
- **`get_results()` on Document AI** returns page blocks directly, with no ZIP to unpack.
- **Helpful TTS errors.** A wrong speaker name returns the list of valid ones.
- **Docs as Markdown** (`.md` on any URL, plus `llms.txt`) made checking facts quick.

## Bugs and surprises

1. **`sarvam-105b-conversations` with strict `json_schema` returned no valid JSON in 12 of 12 calls** (`max_tokens=300`). In the outputs we inspected, the model wrote the first fields correctly, then emitted newlines and spaces until the token limit (`finish_reason: "length"`). Describing the JSON in the prompt as well, or using a forced tool call, fixed it (12/12). Repro: `scripts/spike_conversations.py`.
2. **`sarvam-105b` with `reasoning_effort="low"` often never calls the tool.** On a one-page extraction with `tool_choice: "auto"`, 2 of 4 calls made no tool call, and in one earlier run all 3,000 output tokens went to reasoning. With `"none"`, 4 of 4 worked and ran roughly 10 times faster. Repro: `scripts/spike_chat.py`.

3. **The Python SDK can expose the API key.** `SarvamAI.__init__` uses `os.getenv("SARVAM_API_KEY")` as a default argument, so once the variable is set before import, the key becomes part of the function's signature. `inspect.signature(SarvamAI.__init__)` prints it in full, and tools that show signatures could too. It happened to us in a debug script, and we had to treat the key as leaked. Reading the variable inside the function would fix it.
4. **`sarvam-105b` repeats rejected tool arguments.** When our tool answered "quote not found on page", it often sent the same quotes again, word for word, for up to 6 steps (`reasoning_effort="none"`, temperature 0.2). It also often went over a stated 25-word limit. We now drop exact repeats in code and stop after 3 rounds.
5. **Tool arguments can miss a required field.** Once, `propose_ideas` arrived without its only required field, `ideas`. Check arguments before using them.

6. **`sarvam-105b` miscounts sentences.** Asked which numbered sentence matched an idea, it gave the wrong number. Asking it to copy the words, then finding them in code, worked.
7. **`sarvam-105b-conversations` can name its own input fields.** Given its context as JSON, it once asked the reader about "current_cue". Telling it not to wasn't enough on its own, so we also check for it in code and retry.
8. **The SDK sends `keyterms` as `null`** in speech-to-text form data when none are given, instead of leaving the field out. It did no harm, but it surprised our tests.

## Docs that don't match behaviour

1. **Turning reasoning off on `sarvam-105b`.** The chat page says to pass `reasoning_effort=None` in Python. That still produced reasoning (75–87 completion tokens for a one-word answer). The string `"none"` works, but the page lists only low, medium and high.
2. **Calling `get_results()` early.** The Parse response page says it returns `409` before the job finishes. Called straight after submitting, it raised no error in our runs.
3. **Voices ahead of the SDK.** The voices page refers to `sarvamai` 0.1.53, which was not on PyPI when we checked.

## Wishes

- A way to set "no retention" per request. The workspace default keeps data until an owner changes it, which is hard to explain to an app's users.
- Clearer guidance on bursts. Building our library in bulk met `429` with only a few tasks running side by side, and we found a workable pace by trial and error.
- A cheap "is this photo readable?" check before paying for a full parse.
- A documented typical processing time for short Parse jobs. Ours took about 5.6 s, which matters for a phone UI.
