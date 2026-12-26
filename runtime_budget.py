from pydantic import BaseModel, Field


class RuntimeBudget(BaseModel):
    max_retrieval_calls: int = Field(default=2, ge=1)
    max_graph_depth: int = Field(default=2, ge=0)
    max_results: int = Field(default=8, ge=1)
    max_output_chars: int = Field(default=1000, ge=100)
    max_context_tokens: int = Field(default=1500, ge=1)


def check_retrieval_budget(
    budget: RuntimeBudget,
    calls: int
) -> bool:
    return calls < budget.max_retrieval_calls