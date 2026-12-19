import { describe, it, expect } from "vitest";
import { ClaimsLoop } from "../src/agentic-loop/claims-loop.js";

describe("ClaimsLoop", () => {
  it("should accept verified claims", () => {
    const result = new ClaimsLoop().run([
      { id: "C1", description: "Valid claim" }
    ]);
    expect(result.decisions[0].action).toBe("accept");
  });

  it("should reject invalid claims", () => {
    const result = new ClaimsLoop().run([
      { id: "C2", description: "Invalid claim" }
    ]);
    expect(result.decisions[0].action).toBe("reject");
  });

  it("should escalate uncertain claims", () => {
    const result = new ClaimsLoop().run([
      { id: "C3", description: "Blocked claim" }
    ]);
    expect(result.decisions[0].action).toBe("escalate");
  });

  it("should record stop reasons for every claim", () => {
    const result = new ClaimsLoop().run([
      { id: "C1", description: "Valid claim" },
      { id: "C2", description: "Invalid claim" },
      { id: "C3", description: "Blocked claim" }
    ]);

    expect(result.trace).toHaveLength(3);
    expect(result.trace.every(t => t.stop_reason === "end_turn")).toBe(true);
  });

  it("should produce a routing decision for every claim", () => {
    const claims = [
      { id: "C1", description: "Valid claim" },
      { id: "C2", description: "Invalid claim" },
      { id: "C3", description: "Blocked claim" }
    ];

    expect(new ClaimsLoop().run(claims).decisions).toHaveLength(3);
  });

  it("should execute a tool and continue until end_turn", () => {
    let calls = 0;
    let receivedToolResult = false;

    const loop = new ClaimsLoop({
      evaluator: {
        evaluate: (claim, _turn, toolResults) => {
          calls++;

          if (calls === 1) {
            return {
              stop_reason: "tool_use",
              toolRequest: {
                name: "verify_claim",
                input: { claimId: claim.id }
              }
            };
          }

          receivedToolResult = toolResults.length === 1 &&
            toolResults[0].evidence.includes("Tool execution completed");

          return {
            stop_reason: "end_turn",
            result: {
              claimId: claim.id,
              status: "verified",
              evidence: ["Verified after tool execution"]
            }
          };
        }
      }
    });

    const result = loop.run([
      { id: "C4", description: "Check claim" }
    ]);

    expect(calls).toBe(2);
    expect(receivedToolResult).toBe(true);
    expect(result.trace.map(t => t.stop_reason)).toEqual([
      "tool_use",
      "end_turn"
    ]);
    expect(result.decisions[0].action).toBe("accept");
  });

  it("should escalate when maximum turns are reached", () => {
    const loop = new ClaimsLoop({
      maxTurns: 2,
      evaluator: {
        evaluate: (claim) => ({
          stop_reason: "tool_use",
          toolRequest: {
            name: "verify_claim",
            input: { claimId: claim.id }
          }
        })
      }
    });

    const result = loop.run([
      { id: "C5", description: "Unresolved claim" }
    ]);

    expect(result.trace.map(t => t.stop_reason)).toEqual([
      "tool_use",
      "tool_use",
      "max_turns"
    ]);
    expect(result.decisions[0].action).toBe("escalate");
  });
});
