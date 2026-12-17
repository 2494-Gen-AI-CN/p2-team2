""" The single typed state shared by every node (R-04)"""

from __future__ import annotations

from typing import Annotated, Literal, TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage

# --------------------------------------------------------------------------
# Constants: routes, outcomes, limits.
# Change the route names here if you pick a different business.
# --------------------------------------------------------------------------

Route = Literal[
    "policy_question", #Grounded answer from the documents (R-03)
    "standard_employee", #In-role normal flow request
    "contractor", #contractor rules
    "privileged_access", #needs a security review
    "manager_approval_missing", #cannot proceed without a manager sign-off
]

Outcome = Literal[
    "answered", #grounded answe given
    "submitted_simulated", #simulated task created after human approval
    "rejected_by_person", #human said no at the approval pause
    "escalated_to_person", # review loop has hit its limit, or route needs a human
    "blocked_no_approval", #Request not processed: manager approval missing
    "blocked_account_status", #Account is not active. 
    "unknown", # documents don't have the answer
    "error", # tool or model failure
]

MAX_ATTEMPTS = 2
RESET = "__reset__"

# --------------------------------------------------------------------------
# Structured values that roles pass to each other
# --------------------------------------------------------------------------
class ReviewResult(TypedDict):
    approved: bool
    feedback: str

class PendingAction(TypedDict):
    """What the write tool is about to do. Shown to the human at the pause"""
    action: str
    employee_id: str
    system: str
    access_level: str
    details: str
    simulated: bool #Always true, the UI must say simulated

class Approval(TypedDict):
    approved: bool
    comment: str

def append_or_reset(current: list[str] | None, update: list[str] | None) -> list[str]:
    """Reducer: lets a node append to path, and lets the entry node reset it
        at the start of each new request (the checkpointer keeps state across turns)"""
    if not update:
        return current or []
    if update[0] == RESET:
        return update[1:]
    return (current or []) + update

class AgentState(TypedDict, total=False):
    """The state"""
    #conversation memory (r-12)
    messages:Annotated[list[AnyMessage], add_messages]
    employee_id: str | None

    #input
    message:str
    masked_message:str

    #routing
    route:Route | None

    #Retrieval and Grounded answer
    retrieved_ids: list[str] #ids of documents 
    retrieved_text: str #context passed to the model
    answer:str
    cited_ids: list[str]
    bad_citations:list[str] #flagged

    #record lookup
    record: dict[str,str]

    #work and review loop (r7, r9)
    draft:str
    review: ReviewResult |None
    attempts: int

    #Human approval (r10)
    pending_action:PendingAction
    approval:Approval | None

    #Result(r5, r11)
    outcome:Outcome | None
    error:str # NOT a traceback
    path:Annotated[list[str], append_or_reset] #node names visited

# --------------------------------------------------------------------------
# Per-request reset. Call this in the first node of every request, because
# the checkpointer keeps the previous turn's values for the same thread.
# `messages` is deliberately NOT reset: that is the conversation memory.
# --------------------------------------------------------------------------
def fresh_request(message:str) -> AgentState:
    return{
        "message": message,
        "masked_message": "",
        "route": None, 
        "retrieved_ids": [],
        "retrieved_text": "",
        "answer": "",
        "cited_ids": [],
        "bad_citations": [],
        "record": {},
        "draft": "",
        "review": None,
        "attempts": 0,
        "pending_action": None,
        "approval": None,
        "outcome": None,
        "error": "",
        "path": [RESET] #Triggers the reducer request
    }