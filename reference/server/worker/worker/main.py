import json

from .models import WorkerJob
from .runner import WorkerRunner


def main() -> None:
    runner = WorkerRunner()
    job = WorkerJob(
        id="demo_job_1",
        type="screen_title_abstract",
        payload={
            "reference": {
                "id": "ref_1",
                "title": "Trial of an intervention to improve maternal outcomes",
                "abstract": "This randomized trial measured clinical outcomes in Uganda.",
            },
            "criteria": ["maternal health", "trial", "outcomes"],
        },
    )
    print(json.dumps(runner.run(job), indent=2))


if __name__ == "__main__":
    main()

