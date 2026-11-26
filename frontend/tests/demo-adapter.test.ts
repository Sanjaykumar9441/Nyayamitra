import { describe, expect, it } from "vitest";
import { getDemoReply } from "@/lib/adapters/demo";

describe("demo assistant adapter", () => {
  it("does not claim legal verification and provides no fabricated sources", async () => {
    const reply = await getDemoReply();

    expect(reply.status).toBe("needs-verification");
    expect(reply.sources).toEqual([]);
    expect(reply.answer).toContain("cannot verify");
  });

  it("returns a Telugu response when Telugu is selected", async () => {
    const reply = await getDemoReply("te");

    expect(reply.answer).toContain("ధృవీకరించలేము");
    expect(reply.status).toBe("needs-verification");
  });
});
