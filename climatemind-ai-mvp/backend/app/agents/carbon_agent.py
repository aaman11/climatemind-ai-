"""
Carbon Intelligence Agent.

Deliberate design choice: this agent NEVER lets the LLM invent a quantity or
an emission factor. Structured line items (category + quantity) come from
the request itself; the LLM's only job is to narrate the already-computed,
deterministic result. This is the "evidence before generation" principle
applied concretely — the number is never a generation, only the sentence
around it is.
"""
from __future__ import annotations

import uuid

from app.agents.base import Agent
from app.core.state import AgentOutput, EvidenceItem, EvidenceSource
from app.domain.carbon.calculator import LineItem, calculate_footprint


class CarbonIntelligenceAgent(Agent):
    name = "carbon_intelligence"

    async def run(self, query: str, context: dict) -> AgentOutput:
        raw_items = context.get("line_items", [])
        if not raw_items:
            return self.make_output(
                agent_name=self.name,
                summary=(
                    "No structured line items were provided, so no emissions "
                    "figure can be computed. Provide category + quantity pairs "
                    "(e.g. {'category_key': 'electricity_grid_avg_apac', "
                    "'quantity_kwh': 12000})."
                ),
                evidence=[],
                confidence=0.0,
                warnings=["missing_line_items"],
            )

        line_items = [
            LineItem(category_key=i["category_key"], quantity=i["quantity"], label=i.get("label"))
            for i in raw_items
        ]
        result = calculate_footprint(line_items)

        evidence: list[EvidenceItem] = [
            EvidenceItem(
                id=str(uuid.uuid4()),
                claim=(
                    f"{ci.label}: {ci.quantity} {ci.unit} × {ci.factor_kg_co2e} "
                    f"kg CO2e/{ci.unit} = {ci.total_kg_co2e} kg CO2e"
                ),
                source=EvidenceSource.CALCULATION,
                citation=ci.source_label,
                confidence=1.0,  # arithmetic on a stated factor is not uncertain
                produced_by=self.name,
            )
            for ci in result.line_items
        ]

        summary = self._narrate(result)

        # Confidence reflects factor provenance, not the arithmetic — flag
        # placeholder factors so Verification can downgrade appropriately.
        placeholder_factor_used = any(
            "placeholder" in ci.source_label.lower() for ci in result.line_items
        )
        confidence = 0.65 if placeholder_factor_used else 0.9
        warnings = (
            ["Uses placeholder emission factors — replace with current-year "
             "DEFRA/EPA/Climate TRACE figures before this number is reported externally."]
            if placeholder_factor_used else []
        )

        return self.make_output(
            agent_name=self.name,
            summary=summary,
            evidence=evidence,
            confidence=confidence,
            warnings=warnings,
        )

    @staticmethod
    def _narrate(result) -> str:
        lines = [
            f"Total footprint: {result.total_tonnes_co2e:.3f} tCO2e "
            f"({result.total_kg_co2e:.1f} kg CO2e) across {len(result.line_items)} line item(s)."
        ]
        for scope, total in sorted(result.total_by_scope.items(), key=lambda kv: kv[0].value):
            lines.append(f"  {scope.value}: {total / 1000:.3f} tCO2e")
        return "\n".join(lines)
