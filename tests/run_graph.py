"""Created to test graphs.py"""

from langgraph.types import Command
from src.graph import build_graph
from src.schemas import GroundResponse
from src.chain import validate_citations

def send(graph, text:str, thread_id: str, auto_approve:bool |None = None, employee_id="E003") ->dict:
    """Send one message. If the graph pauses, ask for approval(or use auto_approve). """
    config = {"configurable": {"thread_id" : thread_id}}
    graph.invoke({"message": text, "employee_id": employee_id, "messages": [("user", text)]}, config)
    snap = graph.get_state(config)
    while snap.next: #Paused at the approval step
        pending = snap.tasks[0].interrupts[0].value["pending_action"]
        print(f"PAUSED, about to (SIMULATED): {pending['details']}")
        if auto_approve is None:
            approved = input("  Approve? [y/n] ").strip().lower() == "y"
        else:
            approved = auto_approve
        graph.invoke(Command(resume={"approved": approved, "comment": ""}), config)
        snap = graph.get_state(config)

    values = snap.values
    print(f"    path:   {' > '.join(values['path'])}")
    print(f"    route:   {values.get('route')}")
    print(f"    draft:   {values.get('draft')}")
    print(f"    review:  {values.get('review')}")
    print(f"    outcome:   {values.get('outcome')}")
    print(f"    reply:   {values['messages'][-1].content}")
    print(f"    messages in thread: {len(values['messages'])}")
    print(f"    cited:   {values.get('cited_ids')}")
    return values

if __name__ == "__main__":
    graph = build_graph()
    tests = [
        ("1 answered from docs",       "What is the contractor access policy?", True,  "t1"),
        ("2 tool route, approved", "Give me standard access to the wiki for onboarding documentation", True, "t2"),
        ("3 tool route, rejected", "Give me standard access to the wiki for onboarding documentation", False, "t3"),
        ("4 forced failure", "Give me access [force_error]", None, "t4"),
        ("5 review loop, passes", "[force_review_fail] Give me standard access to the wiki for onboarding documentation", True, "t5"),
        ("6 review loop, hits limit",  "Give me access [always_reject]",        None,  "t6"),
        ("7 manager approval missing", "Access please, no manager approval",    None,  "t7"),
        ("9 not in the documents",     "What is the annual leave policy? How many days do I get?", None, "t9"),
        ("11 not in the documents", "What is the dress code policy?", None, "t11")
    ]
    for label, msg, approve, tid in tests:
        print(f"\n{label}")
        send(graph, msg, tid, auto_approve=approve)

    # R-07: planner and reviewer on different employees, using real records
    extra = [
        ("12 privileged, conditions met",  "I need write access to the finance system", True, "t12", "E009"),
        ("13 privileged, no training/MFA", "I need administrator rights on production", None, "t13", "E004"),
        ("14 contractor asks for admin",   "I need administrator rights on production", None, "t14", "C001"),
        ("15 unknown employee", "Give me access to the wiki because I need to update the project documentation", None, "t17", "E999"),
    ]
    for label, msg, approve, tid, emp in extra:
        print(f"\n{label}")
        send(graph, msg, tid, auto_approve=approve, employee_id=emp)

    print("\n8 follow-up on the same thread (message count should grow)")
    send(graph, "And for a contractor?", "t1")

    print("\n10 fake citation is flagged (no model call)")
    fake = GroundResponse(answer="x", cited_ids=["ZZZ-999", "ACC-001"])
    print("    bad citations:", validate_citations(fake, ["ACC-001"]))
    