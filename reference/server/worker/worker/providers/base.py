from abc import ABC, abstractmethod

from ..models import ReviewReference, ScreeningResult


class ProviderAdapter(ABC):
    provider_name: str

    @abstractmethod
    def screen_title_abstract(self, reference: ReviewReference, criteria: list[str]) -> ScreeningResult:
        raise NotImplementedError

    @abstractmethod
    def summarize_variable(self, variable_name: str, snippets: list[str]) -> str:
        raise NotImplementedError

