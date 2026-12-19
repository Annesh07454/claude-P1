export type StopReason = "tool_use" | "end_turn";

export type ClaimStatus = "verified" | "rejected" | "uncertain";

export interface Claim {
  id: string;
  description: string;
}

export interface ClaimResult {
  claimId: string;
  status: ClaimStatus;
  evidence: string[];
}

export interface RoutingDecision {
  claimId: string;
  action: "accept" | "reject" | "escalate";
  reason: string;
}

export interface ToolRequest {
  name: string;
  input: Record<string, unknown>;
}

export interface TurnResult {
  stop_reason: StopReason;
  toolRequest?: ToolRequest;
  result?: ClaimResult;
}

export interface TurnTrace {
  claimId: string;
  turn: number;
  stop_reason: StopReason | "max_turns";
  action: RoutingDecision["action"] | "execute_tool" | "escalate";
  tool_name?: string;
}

export interface ClaimsLoopResult {
  decisions: RoutingDecision[];
  trace: TurnTrace[];
}

export interface ClaimEvaluator {
  evaluate(
    claim: Claim,
    turn: number,
    toolResults: ClaimResult[]
  ): TurnResult;
}

export interface ToolExecutor {
  execute(request: ToolRequest, claim: Claim): ClaimResult;
}

export class ClaimsLoop {
  private maxTurns: number;
  private evaluator: ClaimEvaluator;
  private toolExecutor: ToolExecutor;

  constructor(options: {
    maxTurns?: number;
    evaluator?: ClaimEvaluator;
    toolExecutor?: ToolExecutor;
  } = {}) {
    this.maxTurns = options.maxTurns ?? 3;

    this.evaluator = options.evaluator ?? {
      evaluate: (claim) => ({
        stop_reason: "end_turn",
        result: {
          claimId: claim.id,
          status: claim.description.toLowerCase().includes("blocked")
            ? "uncertain"
            : claim.description.toLowerCase().includes("invalid")
              ? "rejected"
              : "verified",
          evidence: ["Deterministic claim validation completed"]
        }
      })
    };

    this.toolExecutor = options.toolExecutor ?? {
      execute: (_request, claim) => ({
        claimId: claim.id,
        status: "verified",
        evidence: ["Tool execution completed"]
      })
    };
  }

  run(claims: Claim[]): ClaimsLoopResult {
    const decisions: RoutingDecision[] = [];
    const trace: TurnTrace[] = [];

    for (const claim of claims) {
      let finished = false;
      let turn = 0;
      const toolResults: ClaimResult[] = [];

      while (!finished && turn < this.maxTurns) {
        turn++;

        const response = this.evaluator.evaluate(
          claim,
          turn,
          [...toolResults]
        );

        if (response.stop_reason === "tool_use") {
          if (!response.toolRequest) {
            throw new Error("tool_use response is missing toolRequest");
          }

          const toolResult = this.toolExecutor.execute(
            response.toolRequest,
            claim
          );

          toolResults.push(toolResult);

          trace.push({
            claimId: claim.id,
            turn,
            stop_reason: "tool_use",
            action: "execute_tool",
            tool_name: response.toolRequest.name
          });

          continue;
        }

        if (!response.result) {
          throw new Error("end_turn response is missing claim result");
        }

        let decision: RoutingDecision;

        if (response.result.status === "verified") {
          decision = {
            claimId: claim.id,
            action: "accept",
            reason: "Claim verified"
          };
        } else if (response.result.status === "rejected") {
          decision = {
            claimId: claim.id,
            action: "reject",
            reason: "Claim rejected"
          };
        } else {
          decision = {
            claimId: claim.id,
            action: "escalate",
            reason: "Human review required"
          };
        }

        decisions.push(decision);

        trace.push({
          claimId: claim.id,
          turn,
          stop_reason: "end_turn",
          action: decision.action
        });

        finished = true;
      }

      if (!finished) {
        decisions.push({
          claimId: claim.id,
          action: "escalate",
          reason: "Maximum turns reached"
        });

        trace.push({
          claimId: claim.id,
          turn,
          stop_reason: "max_turns",
          action: "escalate"
        });
      }
    }

    return { decisions, trace };
  }
}
