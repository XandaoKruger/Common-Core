from typing import Any
from pydantic import BaseModel


class ParamSpec(BaseModel):
    """Type declaration of a parameter or return value."""

    type: str


class FunctionDef(BaseModel):
    """One entry of functions_definition.json."""

    name: str
    description: str
    parameters: dict[str, ParamSpec]
    returns: ParamSpec


class PromptItem(BaseModel):
    """One entry of function_calling_tests.json."""

    prompt: str


class FunctionCall(BaseModel):
    """One entry of the output file."""

    prompt: str
    name: str
    parameters: dict[str, Any]
