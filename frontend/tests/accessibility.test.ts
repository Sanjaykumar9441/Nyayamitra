import { describe, expect, it } from "vitest";
import english from "@/messages/en.json";
import telugu from "@/messages/te.json";
import { speechInputSupported, speechOutputSupported } from "@/lib/adapters/speech";

describe("multilingual accessibility resources", () => {
  it("keeps English and Telugu message keys in parity with non-empty copy", () => {
    expect(Object.keys(telugu).sort()).toEqual(Object.keys(english).sort());
    for (const [key, value] of Object.entries(telugu)) {
      expect(value.trim(), `Telugu translation missing for ${key}`).not.toBe("");
    }
  });

  it("falls back to text when browser speech APIs are unavailable", () => {
    expect(speechInputSupported()).toBe(false);
    expect(speechOutputSupported()).toBe(false);
  });
});
