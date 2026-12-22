"""Employee access assistant graph (R-05).

Wires routing, retrieval, review, human approval, checkpointing, and failure handling.
"""
from __future__ import annotations
import logging
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from src.state import RESET, MAX_ATTEMPTS, AgentState, fresh_request
from src.masking import mask
from src.retriever import make_retriever, retrieve_documents, format_results
from src.chain import make_grounded_chain, validate_citations, make_triage_chain, make_review_chain, make_worker_chain
from src.tools import find_employee, create_access_task

log = logging.getLogger(__name__)

STATUS_MESSAGES = {
    "on_leave": "This account is switched off while the employee is on leave. "
                "Access can be restored only with manager and HR approval (ACC-004).",
    "suspended": "This account is suspended, so no access can be requested (ACC-004).",
    "expired": "This contract has ended, so access has expired. It must be requested "
               "again from the start (CON-002).",
    "pending_start": "This person has not started yet. Standard role access is "
                     "granted automatically on the start date (ACC-001).",
    "pending_training": "Security awareness training must be completed before access "
                        "to any internal system is given (CON-001).",
}

def clean_test_markers(message: str) -> str:
    """Remove special testing labels from user's message"""
    markers = ["[force_error]", "[force_review_fail]", "[always_reject]"]

    for marker in markers:
        message = message.replace(marker, "")

    return message.strip()


def lookup_employee(state:AgentState) ->dict:
    """read-only tool step: load the requester's record (R08)"""
    emp_id = state.get("employee_id", "")
    row = find_employee(emp_id)
    if row is None:
        return {"error": f"I could not find an employee with id '{emp_id}'. "
                "Please check the id and try again. "}
    return{"record": {k: v for k, v in row.items() if k !="email"}}

def blocked_account(state:AgentState)->dict:
    """The account is not active, so the request is not processed. """
    status = state["record"]["status"]
    text = STATUS_MESSAGES.get(status, "This account is not active, so the request cannot be processed.")
    return{"outcome": "blocked_account_status", **reply(text)}

def after_lookup(state:AgentState) -> str:
    if state.get("error"):
        return "handle_error"
    if state["record"]["status"] != "active":
        return "blocked_account"
    return "planner"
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
    masked = mask(msg)
    employee_id = state.get("employee_id")
    return {
        **fresh_request(msg),
        "employee_id": employee_id,
        "masked_message": masked,
        "messages": [("user", masked)],
        "path": [RESET, "mask_pii"],
    }

def triage(state: AgentState) ->dict:
    """Classify the request into one route using the LLM"""
    triage_chain = make_triage_chain()
    decision = triage_chain.invoke({            #Send masked user message to the model
        "message": clean_test_markers(state["masked_message"])
    })
   
    return {"route": decision.route}

def answer_from_docs(state: AgentState) -> dict:
    """Answer from retrieved documents, using conversation history to resolve follow-ups."""
    if "[unknown]" in state["masked_message"].lower():
        text = "I do not know."
        return {"answer": text, "outcome": "unknown", **reply(text)}

    history = state.get("messages", [])[:-1]  # Exclude the current user message
    previous_user_messages = [
        str(msg.content)
        for msg in history
        if getattr(msg, "type", "") == "human"
    ]

    question = state["masked_message"]
    followup = question.lower().startswith(("and ", "what about", "how about", "that"))

    if followup and previous_user_messages:
        question = (
            f"Earlier question: {previous_user_messages[-1]}\n"
            f"Follow-up question: {question}"
        )

    retriever = make_retriever(k=3)
    documents = retrieve_documents(question, retriever)
    results = format_results(documents)

    context = results["context"]
    sources = results["sources"]

    chain = make_grounded_chain()
    response = chain.invoke(
        {
            "context": context,
            "sources": sources,
            "question": question
        }
    )

    bad_citations = validate_citations(response, sources)
    cited = [i for i in response.cited_ids if i not in bad_citations]
    if bad_citations:
        log.warning("cited ids that were not retrieved: %s", bad_citations)

    text = response.answer

    if text.strip().rstrip(".").lower() == "i do not know":
        text, cited, outcome = "I do not know.", [], "unknown"
    else:
        outcome = "answered"

    return {
        "retrieved_text": context,
        "retrieved_ids": sources,
        "answer": text,
        "cited_ids": cited,
        "bad_citations": bad_citations,
        "outcome": outcome,
        **reply(text),
    }

def planner(state:AgentState) -> dict:
    """Use the read tool and retrieved policy to draft a recommended action"""
    if "[force_error]" in state["masked_message"].lower(): #test hook for r-11
        raise RuntimeError("forced failure")
    attempts = state.get("attempts", 0) + 1

    retriever = make_retriever(k=3)
    documents = retrieve_documents(state["masked_message"], retriever)
    results = format_results(documents)
    context = results["context"]
    sources = results["sources"]
    review = state.get("review") or {}
    feedback = review.get("feedback") or "None"

    message = clean_test_markers(state["masked_message"])
    worker_chain = make_worker_chain()
    drafts = worker_chain.invoke({
        "message": message,
        "record": state["record"],
        "retrieved_text": context,
        "sources": sources,
        "feedback": feedback
    })

    action = drafts.pending_action.model_dump()
    action["employee_id"] = state["employee_id"]   
    action["simulated"] = True
           
    bad_citations = validate_citations(drafts, sources)
    cited = [doc_id for doc_id in drafts.cited_ids if doc_id not in bad_citations]

    if bad_citations:
        log.warning("Worker returned invalid citation IDs: %s", bad_citations)

    return {
        "attempts": attempts,
        "draft": drafts.draft,
        "pending_action": action,
        "retrieved_text": context,
        "retrieved_ids": sources,
        "cited_ids": cited,
        "bad_citations": bad_citations,
    }

def reviewer(state: AgentState) -> dict:
    """Check the draft against policy and record facts"""
    text = state["masked_message"].lower() 
    attempts = state.get("attempts", 0)
    if "[always_reject]" in text or (
    "[force_review_fail]" in text and attempts < 2
    ):
        return {
            "review": {
                "approved": False,
                "feedback": "The draft needs more detail to satisfy the access request.",
            }
        }

    record = state["record"]

    # Hard rules for privileged access. 
    if state.get("route") == "privileged_access":
        if record.get("worker_type") == "contractor":
            return {"review": {"approved": False, "feedback":
                    "Contractors cannot receive privileged access without a written exception (CON-002)."}}
        if record.get("training_complete") != "yes" or record.get("mfa_enabled") != "yes":
            return {"review": {"approved": False, "feedback":
                    "Privileged access needs completed security training and MFA turned on (SEC-001)."}}

    message = clean_test_markers(state["masked_message"])

    reviewer_chain = make_review_chain()
    result = reviewer_chain.invoke({
        "message": message,
        "record": state["record"],
        "retrieved_text": state["retrieved_text"],
        "draft": state["draft"],
        "pending_action": state["pending_action"],
    })
           
    return {
    "review": {
        "approved": result.approved,
        "feedback": result.feedback,
    }
}
def human_approval(state: AgentState) -> dict:
    """Pause the graph and show a person what is about to happen (R-10)."""
    decision = interrupt({
        "pending_action": state["pending_action"],
        "notice": "SIMULATED action: nothing will happen in the real world.",
    })
    ok = isinstance(decision, dict)
    approved = ok and decision.get("approved") is True   # only a real True approves
    comment = str(decision.get("comment", "")) if ok else ""
    return {"approval": {"approved": approved, "comment": comment}, "path": ["human_approval"]}

def execute_action(state: AgentState) -> dict:
    """Run the simulated write tool. Reachable only through human_approval."""
    approval = state.get("approval") or {}
    if approval.get("approved") is not True:    # the line to point to for R-10
        raise PermissionError("write attempted without an approved pause")
    task = create_access_task(state["pending_action"])
    text = (f"SIMULATED: access task {task['task_id']} created. "
        "Nothing happened in the real world.")
    return {"outcome": "submitted_simulated", **reply(text)}

def escalate(state:AgentState)-> dict:
    """Hand the request to a person (loop limit reached or route needs a human)"""
    text = ("I could not complete this request automatically, so it needs review by a person. "
            "(Simulated: nothing has actually been sent to anyone.)")
    return{"outcome": "escalated_to_person", **reply(text)}

def rejected(state:AgentState) -> dict:
    """The person rejected the action at the approval pause"""
    text = "The action was rejected, so nothing was submitted. "
    return{"outcome":"rejected_by_person", **reply(text)}

def needs_manager_approval(state: AgentState) -> dict:
    """The request has no manager approval, so it is not processed (ACC-003)."""
    text = ("This request cannot be processed yet because it has no manager approval. "
            "Please ask your manager to approve it in the IT service portal.")
    return {"outcome": "blocked_no_approval", **reply(text)}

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

def after_triage(state: AgentState) -> str:
    if state.get("error"):
        return "handle_error"
    return {
        "policy_question": "answer_from_docs",
        "standard_employee": "lookup_employee",
        "contractor": "lookup_employee",
        "privileged_access": "lookup_employee",
        "manager_approval_missing": "needs_manager_approval",
    }[state["route"]]

def after_reviewer(state:AgentState)->str:
    if state.get("error"):
        return "handle_error"
    if state["review"]["approved"]:
        return "human_approval"
    if state["attempts"] >= MAX_ATTEMPTS: # loop limit
        return "escalate"
    return "planner"

def after_approval(state: AgentState) -> str:
    return "execute_action" if state["approval"]["approved"] is True else "rejected"

# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------
def build_graph(checkpointer=None):
    g = StateGraph(AgentState)

    for name, fn in [
        ("mask_pii", mask_pii), ("triage", triage), ("answer_from_docs", answer_from_docs),
        ("lookup_employee", lookup_employee), ("blocked_account", blocked_account),
        ("planner", planner), ("reviewer", reviewer), ("execute_action", execute_action),
        ("escalate", escalate), ("rejected", rejected), ("handle_error", handle_error),
        ("needs_manager_approval", needs_manager_approval),
    ]:
        g.add_node(name, safe(name, fn))
    # Not wrapped in safe(): interrupt() works by raising an exception that must pass through.
    g.add_node("human_approval", human_approval)

    g.add_edge(START, "mask_pii")
    g.add_conditional_edges("mask_pii", go("triage"), ["triage", "handle_error"])
    g.add_conditional_edges(
        "triage", after_triage,
        ["answer_from_docs", "lookup_employee", "needs_manager_approval", "handle_error"],
    )
    g.add_conditional_edges("answer_from_docs", go(END), [END, "handle_error"])
    g.add_conditional_edges(
        "lookup_employee", after_lookup, ["planner", "blocked_account", "handle_error"])
    g.add_conditional_edges("planner", go("reviewer"), ["reviewer", "handle_error"])
    g.add_conditional_edges(
        "reviewer", after_reviewer,
        ["human_approval", "planner", "escalate", "handle_error"],
    )
    g.add_conditional_edges("human_approval", after_approval, ["execute_action", "rejected"])
    g.add_conditional_edges("execute_action", go(END), [END, "handle_error"])

    for terminal in ("escalate", "rejected", "handle_error",
                     "needs_manager_approval", "blocked_account"):
        g.add_edge(terminal, END)

    return g.compile(checkpointer=checkpointer or MemorySaver())