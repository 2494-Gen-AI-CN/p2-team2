"""Created to test graphs.py"""

from langgraph.types import Command
from src.graph import build_graph
from src.schemas import GroundResponse
from src.chain import validate_citations

def send(graph, text:str, thread_id: str, auto_approve:bool |None = None) ->dict:
    """Send one message. If the graph pauses, ask for approval(or use auto_approve). """
    config = {"configurable": {"thread_id" : thread_id}}
    graph.invoke({"message": text, "employee_id": "E001", "messages": [("user", text)]}, config)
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
    print(f"    outcome:   {values.get('outcome')}")
    print(f"    reply:   {values['messages'][-1].content}")
    print(f"    messages in thread: {len(values['messages'])}")
    print(f"    cited:   {values.get('cited_ids')}")
    return values

if __name__ == "__main__":
    graph = build_graph()
    tests = [
        ("1 answered from docs",       "What is the contractor access policy?", True,  "t1"),
        ("2 tool route, approved",     "Give me access to the wiki",            True,  "t2"),
        ("3 tool route, rejected",     "Give me access to the wiki",            False, "t3"),
        ("4 forced failure",           "Give me access [force_error]",          None,  "t4"),
        ("5 review loop, passes",      "Give me access [force_review_fail]",    True,  "t5"),
        ("6 review loop, hits limit",  "Give me access [always_reject]",        None,  "t6"),
        ("7 manager approval missing", "Access please, no manager approval",    None,  "t7"),
        ("9 not in the documents",     "What is the annual leave policy? How many days do I get?", None, "t9"),
    ]
    for label, msg, approve, tid in tests:
        print(f"\n{label}")
        send(graph, msg, tid, auto_approve=approve)

    print("\n8 follow-up on the same thread (message count should grow)")
    send(graph, "And for a contractor?", "t1")

    print("\n10 fake citation is flagged (no model call)")
    fake = GroundResponse(answer="x", cited_ids=["ZZZ-999", "ACC-001"])
    print("    bad citations:", validate_citations(fake, ["ACC-001"]))
    