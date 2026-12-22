from pydantic import BaseModel, Field
from typing import Literal

class GroundResponse(BaseModel):
    answer: str = Field(
        description="The answer to the user's question, based only on the retrieved context.",
    )
    cited_ids: list[str] = Field(
        description="The IDs of the retrieved policy documents that support the answer.",
    )

class ReviewDecision(BaseModel):
    approved: bool = Field(
        description="Whether or not the review is approved."
                           )
    feedback: str = Field(
        description="The feedback of the review."
    )

class pendingAction(BaseModel):
    action: str
    employee_id: str
    system: str
    access_level: str = Field(
        description="The explicitly requested access level. If none is specified, use 'unspecified'. Never guess."
    )
    details: str
    simulated: bool

class WorkerDecision(BaseModel):
    draft: str = Field(
        description="Explanation of the proposed action."
    )
    pending_action: pendingAction = Field(
        description="The proposed action."
    )
    cited_ids: list[str] = Field(
        default_factory=list,
        description=(
            "IDs of retrieved policy documents that directly support the proposed action. "
            "Only use IDs provided in the retrieved sources.")
        )

class TriageDecision(BaseModel):
    route: Literal["policy_question", "standard_employee", "contractor", "privileged_access", "manager_approval_missing"] = Field(
        description="The one route that best fits the request."
    )
    reason: str = Field(
        description="One short sentence explaining the choice."
    )

class OnBoardingState(BaseModel):
    review_attempts : int = 0
    outcome : str
    user_message : str