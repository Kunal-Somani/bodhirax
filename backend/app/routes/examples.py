import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.routes.datasets import (
    CreateDatasetRequest,
    CreateTestCaseRequest,
    create_dataset,
    create_test_case,
)
from app.routes.prompts import (
    CreatePromptRequest,
    CreatePromptVersionRequest,
    create_prompt,
    create_prompt_version,
)

router = APIRouter(prefix="/api/examples", tags=["examples"])

EXAMPLES_DIR = Path(__file__).resolve().parents[3] / "examples"


@router.get("")
async def list_examples() -> list[str]:
    if not EXAMPLES_DIR.is_dir():
        return []
    names = sorted(p.name for p in EXAMPLES_DIR.iterdir() if p.is_dir())
    return [name for name in names if (EXAMPLES_DIR / name / "prompt.json").is_file()]


@router.post("/{name}/load", status_code=201)
async def load_example(name: str) -> dict:
    example_dir = EXAMPLES_DIR / name
    prompt_path = example_dir / "prompt.json"
    dataset_path = example_dir / "dataset.json"
    if not prompt_path.is_file() or not dataset_path.is_file():
        raise HTTPException(status_code=404, detail=f"example not found: {name}")

    prompt_data = json.loads(prompt_path.read_text())
    dataset_data = json.loads(dataset_path.read_text())

    prompt = await create_prompt(CreatePromptRequest(name=prompt_data["name"]))
    version_request = CreatePromptVersionRequest(
        template=prompt_data["template"], variables=prompt_data.get("variables", [])
    )
    version = await create_prompt_version(prompt["id"], version_request)

    dataset = await create_dataset(CreateDatasetRequest(name=dataset_data["name"]))
    for case in dataset_data["cases"]:
        await create_test_case(
            dataset["id"],
            CreateTestCaseRequest(input_vars=case["input_vars"], expected_output=case.get("expected_output")),
        )

    return {
        "prompt_id": prompt["id"],
        "prompt_version_id": version["id"],
        "dataset_id": dataset["id"],
    }
