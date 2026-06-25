from dataclasses import dataclass


@dataclass
class PromptVersion:
    id: int
    template: str


@dataclass
class TestCase:
    id: int
    input_vars: dict
    expected_output: str | None
