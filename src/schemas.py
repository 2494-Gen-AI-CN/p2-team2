from pydantic import BaseModel, Field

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

class OnBoardingState(BaseModel):
    review_attempts : int = 0
    outcome : str
    user_message : str