from __future__ import annotations

from pydantic import BaseModel, ConfigDict, model_validator


class VerifierItemResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    present: bool
    evidence: str | None = None

    @model_validator(mode="after")
    def validate_evidence_when_present(self) -> VerifierItemResult:
        if self.present:
            if not self.evidence:
                raise ValueError("evidence must be provided when present=true")
            collapsed = " ".join(self.evidence.strip().split())
            if len(collapsed) > 200 or len(collapsed.split(" ")) < 3:
                raise ValueError("evidence must be <= 200 chars and >= 3 tokens")
        return self


class VerifierResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    results: list[VerifierItemResult]


def parse_verifier_response(raw_json: str, requested_ids: set[str]) -> VerifierResponse:
    """Validate verifier JSON payload and ensure all IDs belong to requested_ids."""
    parsed = VerifierResponse.model_validate_json(raw_json)
    for item in parsed.results:
        if item.id not in requested_ids:
            raise ValueError(f"Unexpected misconception id from verifier: {item.id!r}")
    return parsed
