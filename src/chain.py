"""Building grounded answer chain using Bedrock"""

from langchain_aws import ChatBedrockConverse
from src.config import CHAT_MODEL_ID, REGION, AWS_PROFILE
from src.schemas import GroundResponse, ReviewDecision, TriageDecision, WorkerDecision
from src.prompts import prompt, triage_prompt, worker_prompt, reviewer_prompt

def make_model():
    """Initialize Amazon Bedrock model"""
    return ChatBedrockConverse(
        model=CHAT_MODEL_ID,
        region_name=REGION,
        credentials_profile_name=AWS_PROFILE, 
        temperature=0.2,
        max_tokens=400
    )

def make_grounded_model():
    """Configure the model to return responses matching GroundResponse."""
    model = make_model()
    return model.with_structured_output(GroundResponse)

def make_grounded_chain():
    """Connect the prompt template to the structured-output model."""
    model = make_grounded_model()
    return prompt | model

def make_triage_model():
    """Configure the model to return responses matching TriageDecision."""
    model = make_model()
    return model.with_structured_output(TriageDecision)

def make_triage_chain():
    """Connect the prompt template to the structured-output model."""
    model = make_triage_model()
    return triage_prompt | model

def make_review_model():
    """Configure the model to return responses matching ReviewDecision."""
    model = make_model()
    return model.with_structured_output(ReviewDecision)

def make_review_chain():
    """Connect the prompt template to the structured-output model."""
    model = make_review_model()
    return reviewer_prompt | model

def make_worker_model():
    """Configure the model to return responses matching WorkerDecision."""
    model = make_model()
    return model.with_structured_output(WorkerDecision)

def make_worker_chain():
    """Connect the prompt template to the structured-output model."""
    model = make_worker_model()
    return worker_prompt | model

def validate_citations(response, retrieved_ids):
    """Check that every cited document ID was actually retrieved."""
    invalid_ids = [doc_id for doc_id in response.cited_ids if doc_id not in retrieved_ids]
    return invalid_ids

if __name__ == "__main__":
    # Testing chain using sample information
    chain = make_grounded_chain()

    context = "Contractors must complete security awareness training before receiving access."
    sources = ["CON-001", "SEC-002"]
    question = "What training must contractors complete before receiving access?"

    response = chain.invoke({
        "context": context,
        "sources": sources,
        "question": question
    })
    
    print(response.answer)
    print(response.cited_ids)

    bad_citations = validate_citations(response, sources)

    print("Invalid citations:", bad_citations)