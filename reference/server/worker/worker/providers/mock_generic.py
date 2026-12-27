from datetime import UTC, datetime

from ..models import ReviewReference, ScreeningResult
from .base import ProviderAdapter


class MockGenericAdapter(ProviderAdapter):
    def __init__(self, provider_name: str) -> None:
        self.provider_name = provider_name

    def screen_title_abstract(self, reference: ReviewReference, criteria: list[str]) -> ScreeningResult:
        combined = f"{reference.title} {reference.abstract}".lower()
        include_terms = ("intervention", "trial", "effect", "screening", "outcome")
        decision = "included" if any(term in combined for term in include_terms) else "excluded"
        reason = (
            f"{self.provider_name} mock review matched {len(criteria)} criteria against title and abstract."
            if decision == "included"
            else f"{self.provider_name} mock review did not find enough evidence in the abstract."
        )
        return ScreeningResult(
            reference_id=reference.id,
            decision=decision,
            reason=reason,
            provider=self.provider_name,
            completed_at=datetime.now(UTC),
        )

    def summarize_variable(self, variable_name: str, snippets: list[str]) -> str:
        if not snippets:
            return f"{self.provider_name} has no extracted evidence yet for {variable_name}."
        joined = " ".join(snippets[:4])
        return f"{self.provider_name} draft synthesis for {variable_name}: {joined}"
