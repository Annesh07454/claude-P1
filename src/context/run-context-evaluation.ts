import { mkdir, writeFile } from "node:fs/promises";
import { ContextManager, type ContextItem } from "./context-manager.js";

async function main() {
  const outputDir = "submission/system2_context_strategy";
  const runId = `context-${new Date().toISOString().replace(/[:.]/g, "-")}`;

  await mkdir(`${outputDir}/runs/${runId}`, { recursive: true });

  const questions = Array.from({ length: 6 }, (_, index) => ({
    id: `Q${index + 1}`,
    question: `What is the verified fact for question ${index + 1}?`,
    expectedAnswer: `Verified fact ${index + 1}`,
    evidence: `Verified fact ${index + 1}. This is the supporting evidence for question ${index + 1}.`,
    noise: `Unrelated background information for question ${index + 1}. `.repeat(20)
  }));

  const items: ContextItem[] = questions.flatMap((q) => [
    {
      id: `${q.id}-evidence`,
      content: q.evidence,
      priority: 100
    },
    {
      id: `${q.id}-noise`,
      content: q.noise,
      priority: 1
    }
  ]);

  const manager = new ContextManager(300);
  const normal = manager.assemble(items);
  const selectedIds = new Set(normal.items.map((item) => item.id));

  const controlItems = items.map((item) => ({
    ...item,
    priority: item.id.endsWith("-noise") ? 100 : 1
  }));

  const control = manager.assemble(controlItems);
  const controlIds = new Set(control.items.map((item) => item.id));

  const evaluate = (selected: Set<string>) =>
    questions.map((q) => {
      const success = selected.has(`${q.id}-evidence`);

      return {
        run_id: runId,
        question_id: q.id,
        question: q.question,
        expected_answer: q.expectedAnswer,
        answer: success ? q.expectedAnswer : "Insufficient evidence",
        success
      };
    });

  const normalResults = evaluate(selectedIds);
  const controlResults = evaluate(controlIds);

  const toJsonl = (rows: unknown[]) =>
    rows.map((row) => JSON.stringify(row)).join("\n") + "\n";

  await writeFile(
    `${outputDir}/eval.jsonl`,
    toJsonl(normalResults)
  );

  await writeFile(
    `${outputDir}/eval_control.jsonl`,
    toJsonl(controlResults)
  );

  await writeFile(
    `${outputDir}/runs/${runId}/budget.json`,
    JSON.stringify({
      run_id: runId,
      raw_tokens: normal.budget.rawTokens,
      assembled_tokens: normal.budget.assembledTokens,
      reduction_percent: normal.budget.reductionPercent,
      max_tokens: 300,
      selected_items: normal.budget.itemCount
    }, null, 2) + "\n"
  );

  console.log("Run ID:", runId);
  console.log("Raw tokens:", normal.budget.rawTokens);
  console.log("Assembled tokens:", normal.budget.assembledTokens);
  console.log("Reduction:", normal.budget.reductionPercent + "%");
  console.log("Normal evaluation:", normalResults.filter(r => r.success).length, "/ 6");
  console.log("Control evaluation:", controlResults.filter(r => r.success).length, "/ 6");
  console.log("Evidence saved to:", outputDir);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
