import { expect, test } from "vitest";
import type { Label } from "./api";
import { sums } from "./results";

const say = (...labels: Label[]) => { const s = sums(labels); return [s.title, s.cheer]; };

test("the heading is true for every mix of verdicts", () => {
  expect(say()).toEqual(["In your own words", "It all stuck"]);
  expect(say("recalled")).toEqual(["You remembered it", "It all stuck"]);
  expect(say("recalled", "recalled_after_cue")).toEqual(["You remembered all 2 ideas", "It all stuck"]);
  expect(say("recalled", "partial")).toEqual(["You remembered all 2 ideas", "Look what stuck"]);
  expect(say("recalled", "partial", "absent")).toEqual(["You remembered 2 of 3 ideas", "Look what stuck"]);
  expect(say("absent", "could_not_answer")).toEqual(["None of these came up this time", "Now we know what to ask you"]);
  expect(say("absent", "contradicted")).toEqual(["Here is how it compares", "Now we know what to ask you"]);
  expect(say("absent", "unsure")).toEqual(["Here is how it compares", "Now we know what to ask you"]);
});

test("what is kept and what comes back is said exactly", () => {
  expect(sums(["recalled", "partial"])).toMatchObject({ detail: "1 in full and 1 in part. ", keep: "You had part of 1 idea. Tembo will ask you about the rest." });
  expect(sums(["partial", "partial"]).detail).toBe("All of them in part. ");
  expect(sums(["recalled", "still_contradicted"]).keep).toBe("1 idea is yours now. Tembo will ask you about the one that slipped away.");
  expect(sums(["recalled", "unsure"]).keep).toBe("Tembo couldn't tell about 1 idea, and will ask you again.");
  expect(sums(["recalled"]).keep).toBe("It all stuck. Tembo keeps it for you.");
  expect(sums([]).keep).toBe("Your words are safe with Tembo.");
});
