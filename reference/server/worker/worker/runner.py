from .models import ReviewReference, WorkerJob
from .providers.mock_generic import MockGenericAdapter
from .providers.mock_openai import MockOpenAIAdapter


class WorkerRunner:
    def __init__(self) -> None:
        self.providers = {
            "openai": MockOpenAIAdapter(),
            "gemini": MockGenericAdapter("gemini"),
            "perplexity": MockGenericAdapter("perplexity"),
            "deepseek": MockGenericAdapter("deepseek"),
        }

    def run(self, job: WorkerJob) -> dict:
        provider = self.providers[job.provider]
        if job.type == "screen_title_abstract":
            reference = ReviewReference(**job.payload["reference"])
            criteria = job.payload.get("criteria", [])
            result = provider.screen_title_abstract(reference, criteria)
            return result.model_dump(mode="json")
        if job.type == "summarize_variable":
            summary = provider.summarize_variable(
                variable_name=job.payload["variable_name"],
                snippets=job.payload.get("snippets", []),
            )
            return {"provider": provider.provider_name, "summary": summary}
        raise ValueError(f"Unsupported job type: {job.type}")
