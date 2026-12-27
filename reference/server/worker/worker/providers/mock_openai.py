from .mock_generic import MockGenericAdapter


class MockOpenAIAdapter(MockGenericAdapter):
    def __init__(self) -> None:
        super().__init__(provider_name="openai")
