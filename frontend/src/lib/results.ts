import type { Label } from "./api";

/** What a check adds up to, in words that are true for every mix of verdicts. Used on the results page, once before it is finished and once after. */
export function sums(labels: Label[]) {
  const count = (...of: Label[]) => labels.filter((l) => of.includes(l)).length;
  const all = labels.length, whole = count("recalled", "recalled_after_cue"), part = count("partial"), unsure = count("unsure"), silent = count("absent", "could_not_answer");
  const came = whole + part, gone = all - came - unsure, ideas = (n: number) => `${n} idea${n === 1 ? "" : "s"}`;
  return {
    came,
    title: !all ? "In your own words"
      : came === all ? (all === 1 ? "You remembered it" : `You remembered all ${ideas(all)}`)
      : came ? `You remembered ${came} of ${ideas(all)}`
      : silent === all ? "None of these came up this time" : "Here is how it compares",
    cheer: whole === all ? "It all stuck" : came ? "Look what stuck" : "Now we know what to ask you",
    detail: !part ? "" : whole ? `${whole} in full and ${part} in part. ` : came === 1 ? "In part. " : "All of them in part. ",
    keep: gone ? `${came ? `${ideas(came)} ${came === 1 ? "is" : "are"} yours now. ` : ""}Tembo will ask you about the ${came ? (gone === 1 ? "one" : gone) : ideas(gone)} that slipped away.`
      : unsure ? `Tembo couldn't tell about ${ideas(unsure)}, and will ask you again.`
      : part ? `You had part of ${ideas(part)}. Tembo will ask you about the rest.`
      : all ? "It all stuck. Tembo keeps it for you." : "Your words are safe with Tembo.",
  };
}
