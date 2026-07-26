"""
Verification Agent.

This is a gate, not a generator — it never produces new claims, only
evaluates the ones already on the state. Structurally, the orchestrator graph
routes every agent output through here before Writer can touch it (see
graph/orchestrator.py), so this can't be silently bypassed by adding a new
agent later.

Checks performed (deliberately simple and auditable, not LLM-judged):
  1. Every AgentOutput has at least one evidence item, OR an explicit warning
     explaining why it doesn't (e.g. "no_results").
  2. Aggregate confidence meets the configured minimum.
  3. Any agent-reported warnings are surfaced, not silently dropped.
"""
from __future__ import annotations

from app.core.config import Settings
from app.core.state import AgentOutput, VerificationResult


class VerificationAgent:
    name = "verification"

    def __init__(self, settings: Settings):
        self._settings = settings

    def run(self, agent_outputs: dict[str, AgentOutput]) -> VerificationResult:
        if not agent_outputs:
            return VerificationResult(
                passed=False,
                aggregate_confidence=0.0,
                unsupported_claims=[],
                notes=["No agent outputs to verify."],
            )

        unsupported_claims: list[str] = []
        notes: list[str] = []
        confidences: list[float] = []

        for agent_name, output in agent_outputs.items():
            confidences.append(output["confidence"])

            if not output["evidence"] and "no_results" not in output.get("warnings", []) \
                    and "missing_line_items" not in output.get("warnings", []):
                unsupported_claims.append(
                    f"{agent_name}: produced a summary with zero supporting evidence items."
                )

            for warning in output.get("warnings", []):
                notes.append(f"{agent_name}: {warning}")

        aggregate_confidence = round(sum(confidences) / len(confidences), 3)
        passed = (
            aggregate_confidence >= self._settings.min_acceptable_confidence
            and not unsupported_claims
        )

        if not passed and aggregate_confidence < self._settings.min_acceptable_confidence:
            notes.append(
                f"Aggregate confidence {aggregate_confidence} is below the "
                f"minimum threshold {self._settings.min_acceptable_confidence}."
            )

        return VerificationResult(
            passed=passed,
            aggregate_confidence=aggregate_confidence,
            unsupported_claims=unsupported_claims,
            notes=notes,
        )
