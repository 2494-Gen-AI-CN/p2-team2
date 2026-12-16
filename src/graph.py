"""Graph skeleton (R-05). Wiring, routing, review loop, approval pause, checkpointer
    and failure path are REAL. Node bodies marked STUB are placeholders 
    that will be replaced one at a time."""

from __future__ import annotations
import logging
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from src.state import RESET, MAX_ATTEMPTS, AgentState, fresh_request

log = logging.getLogger(__name__)

# --------------------------------------------------------------------------
# Failure handling (R-11): any exception inside a node becomes a readable
# error in the state, and the router sends the request to handle_error.
# --------------------------------------------------------------------------
def safe(name:str, fn):
    def wrapper(state: AgentState) -> dict:
        try:
            out = dict(fn(state))
        except Exception:
            log.exception("node %s failed", name) #traceback will only go to the log
            return{
                "error":"Something went wrong while handling your request. "
                        "Please try again or contact support.",
                "path":[name]
            }
        out.setdefault("path", [name])
        return out
    return wrapper

def reply(text:str) -> dict:
    """Store assistant's reply in the conversation memory (R-12)"""
    return {"messages": [("assistant", text)]}

#-------------------------------------------------------------------------
# Nodes
#------------------------------------------------------------------------------

def mask_pii(state:AgentState) ->dict:
    """Start a fresh request and mask emails and phones before any model sees them"""
    msg = state["message"]
    masked = msg
    return{**fresh_request(msg), "masked_message":masked, "path":[RESET, "mask_pii"]}

def triage(state: AgentState) ->dict:
    """Classify the request into one route"""
    text = state["masked_message"].lower() #Thanu's model-based classifier goes here
    if "no manager approval" in text:
        route="manager_approval_missing"
    elif "policy" in text or "how do i" in text or "what is" in text:
        route="policy_question"
    elif "contractor" in text:
        route="contractor"
    elif "production" in text or "admin" in text or "privileged" in text:
        route = "privileged_access"
    else:
        route="standard_employee"
    return {"route": route}

def answer_from_docs(state:AgentState) ->dict:
    """Answer only from retrieved documents, or say 'i don't know'"""
    if "[unknown]" in state["masked_message"].lower(): #Paul's grounded chain (r-03)
        text = "I don't know."
        return{"answer": text, "outcome": "unknown", **reply(text)}
    text = "(stub) Answer from the documents"
    return {"answer": text, "cited_ids": ["POL-001"], "retrieved_ids": ["POL-001"], 
            "outcome": "answered", **reply(text)}

def planner(state:AgentState) -> dict:
    """Use the read tool and retrieved policy to draft a recommended action"""
    if "[force_error]" in state["masked_message"].lower(): #test hook for r-11
        raise RuntimeError("forced failure")
    attempts = state.get("attempts", 0) + 1
    #STUB: thanu/paul role promtp, record lookup and retrival go here
    return{
        "attempts": attempts,
        "draft": f"(stub) draft #{attempts}",
        "pending_action":{
            "action": "create_access_task",
            "employee_id": "E-000",
            "system":"stub-system",
            "details": "Create an access task(stub)", 
            "simulated": True
        },
    }

def reviewer(state: AgentState) -> dict:
    """Checl the draft against policy and record facts"""
    text = state["masked_message"].lower() #Pauls review prompt goes here (r-09)
    attempts = state.get("attempts", 0)
    if "[always_reject]" in text or ("[force_review_fail]" in text and attempts < 2):
        return {"review": {"approved": False, "feedback": "(stub) needs more detail"}}
    return{"review": {"approved": True, "feedback":""}}

def human_approval(state:AgentState)->dict:
    """pause the graph and show a person what is about to happen (R-10)."""
    decision = interrupt({"pending_action": state["pending_action"]})
    return{"approval": decision, "path":["human_approval"]}

def execute_action(state:AgentState)->dict:
    """Run the simulated write tool. Reachable only through human_approval"""
    #STUB: Paul's write tool is called here
    text ="SIMULATED: access task created. nothing happend in the real-world"
    return {"outcome": "submitted_simulated", **reply(text)}

def escalate(state:AgentState)-> dict:
    """Hand the request to a person (looop limit reached or route needs a human)"""
    text = "I could not complete this automatically, so it has been passed to a person."
    return{"outcome": "escalated_to_person", **reply(text)}

def rejected(state:AgentState) -> dict:
    """The person rejected the action at the approval pause"""
    text = "The action was rejected, so nothing was submitted. "
    return{"outcome":"rejected_by_person", **reply(text)}

def handle_error(state:AgentState)->dict:
    """End at the named error outcome with a message the user can read"""
    return{"outcome":"error", **reply(state["error"])}

# --------------------------------------------------------------------------
# Routing: plain Python, the model never decides these
# --------------------------------------------------------------------------
def go(next_node:str):
    """Next node, unless an earlier node recorded an error"""
    def router(state:AgentState)->str:
        return "handle_error" if state.get("error") else next_node
    return router

def after_triage(state:AgentState)->str:
    if state.get("error"):
        return "handle_error"
    return{
        "policy_question": "answer_from_docs",
        "standard_employee":"planner",
        "contractor":"planner",
        "privileged_access":"planner",
        "manager_approval_missing": "escalate",
    }[state["route"]]

def after_reviewer(state:AgentState)->str:
    if state.get("error"):
        return "handle_error"
    if state["review"]["approved"]:
        return "human_approval"
    if state["attempts"] >= MAX_ATTEMPTS: # loop limit
        return "escalate"
    return "planner"

def after_approval(state:AgentState)->str:
    return "execute_action" if state["approval"]["approved"] else "rejected"

# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------

def build_graph(checkpointer=None):
    g = StateGraph(AgentState)

    for name, fn in [
        ("mask_pii", mask_pii), ("triage", triage), ("answer_from_docs", answer_from_docs),
        ("planner", planner), ("reviewer", reviewer), ("execute_action", execute_action),
        ("escalate", escalate), ("rejected", rejected), ("handle_error", handle_error),
    ]:
       g.add_node(name, safe(name, fn))
    g.add_node("human_approval", human_approval)

    g.add_edge(START, "mask_pii")
    g.add_conditional_edges("mask_pii", go("triage"), ["triage", "handle_error"])
    g.add_conditional_edges(
       "triage", after_triage,
       ["answer_from_docs", "planner", "escalate", "handle_error"],
    )
    g.add_conditional_edges("answer_from_docs", go(END), [END, "handle_error"])
    g.add_conditional_edges("planner", go("reviewer"), ["reviewer", "handle_error"])
    g.add_conditional_edges(
        "reviewer", after_reviewer,
        ["human_approval", "planner", "escalate", "handle_error"],
    )
    g.add_conditional_edges("human_approval", after_approval, ["execute_action", "rejected"])
    g.add_conditional_edges("execute_action", go(END), [END, "handle_error"])

    for terminal in ("escalate", "rejected", "handle_error"):
        g.add_edge(terminal, END)

    return g.compile(checkpointer=checkpointer or MemorySaver())