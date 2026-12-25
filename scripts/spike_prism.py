"""Spike 3: sarvam-prism choice (quote in instructions) and quote-only noul."""

from _common import client, save, timed

QUOTE = "To act against one another, then, is contrary to nature"
IDEA = "Working against other people goes against our nature"
FLIPPED = "Working against other people is natural"
CRITERIA = {
    "recalled": "The retelling clearly states this idea, in any wording or language",
    "partial": "The retelling states part of it, or states it vaguely",
    "contradicted": "The retelling states something that conflicts with this idea",
    "absent": "The retelling does not address this idea at all",
}
RETELLINGS = {
    "recalled": "Marcus कहता है कि हम cooperation के लिए बने हैं, एक दूसरे के against काम करना nature के खिलाफ है।",
    "contradicted": "Marcus कहता है कि एक दूसरे के against काम करना बिल्कुल natural है, यही इंसान का nature है।",
    "absent": "Marcus कहता है कि किताबें फेंक दो और अपने mind पर ध्यान दो।",
}


def main() -> None:
    c = client()
    choice, tokens, latencies = {}, 0, []
    for expected, retelling in RETELLINGS.items():
        r, ms = timed(lambda: c.decisions.create(
            model="sarvam-prism",
            state={"book_title": "Meditations", "lens": "absorb", "retelling": retelling},
            questions={"idea_1": {
                "type": "choice",
                "instructions": f'The reader retold a passage. Idea: {IDEA} (Source quote: "{QUOTE}"). '
                                "How does the reader's retelling treat this idea?",
                "criteria": CRITERIA,
            }},
        ))
        a = r.answers["idea_1"]
        choice[expected] = {"choice": a.choice, "confidence": a.confidence, "probabilities": a.probabilities, "ms": ms}
        tokens += r.usage.input_tokens
        latencies.append(ms)
    noul = {}
    for label, claim in (("supported", IDEA), ("flipped", FLIPPED), ("hindi_claim", "दूसरों के विरुद्ध काम करना प्रकृति के विपरीत है")):
        r, ms = timed(lambda: c.decisions.create(
            model="sarvam-prism", state={"quote": QUOTE},
            questions={"s": {"type": "noul", "instructions": f"Does this quote directly support this statement: {claim}"}},
        ))
        noul[label] = {"noul": r.answers["s"].noul, "ms": ms}
        tokens += r.usage.input_tokens
        latencies.append(ms)
    save("prism", {
        "choice_matches_all": all(v["choice"] == k for k, v in choice.items()),
        "probabilities_sum_to_1": all(abs(sum(v["probabilities"].values()) - 1) < 0.02 for v in choice.values()),
        "noul_separates_flip": noul["supported"]["noul"] >= 0.85 > noul["flipped"]["noul"],
    }, {"choice": choice, "noul": noul, "latency_ms": sorted(latencies), "input_tokens": tokens, "est_inr": round(tokens * 4 / 1e6, 6)})


if __name__ == "__main__":
    main()
