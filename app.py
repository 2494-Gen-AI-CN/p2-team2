import uuid
import streamlit as st
from langgraph.types import Command

from src.graph import build_graph
from src.logger import log_request

@st.cache_resource
def get_graph():
    return build_graph()


graph = get_graph()

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

config = {
    "configurable": {
        "thread_id": st.session_state.thread_id,
    }
}

st.title("Employee Access Assistant")

if st.sidebar.button("New Conversation"):
    st.session_state.thread_id = str(uuid.uuid4())
    st.rerun()

if "logged_request_ids" not in st.session_state:
    st.session_state.logged_request_ids = set()

employee_id = st.sidebar.text_input("Employee ID", value="E001")

#Submit only the new message. graph adds its masked version to memory
prompt = st.chat_input("Ask a question or request access")
if prompt:
    st.session_state.active_request_id = str(uuid.uuid4())
    st.session_state.active_request_message = prompt
    graph.invoke(
        {"message": prompt, "employee_id": employee_id},
        config,
    )
    st.rerun()

snapshot = graph.get_state(config)
values = snapshot.values

request_id = st.session_state.get("active_request_id")

if(
    request_id
    and request_id not in st.session_state.logged_request_ids
    and values.get("outcome")
    and not snapshot.next
):
    log_request(
        request_id=request_id,
        message=st.session_state.active_request_message,
        route=values.get("route"),
        retrieved_ids=values.get("retrieved_ids", []),
        outcome=values.get("outcome"),
    )
    st.session_state.logged_request_ids.add(request_id)

#show conversation stored for the thread
for message in values.get("messages", []):
    role="assistant" if message.type == "ai" else "user"
    with st.chat_message(role):
        st.write(message.content)

#Show the details for the latest request
if values:
    st.subheader("Request details")
    st.write("Route:", values.get("route", ""))
    outcome = values.get("outcome")
    if outcome is None and snapshot.next:
        outcome = "awaiting_approval"
    st.write("Outcome:", outcome or "")
    st.write("Sources:", values.get("retrieved_ids", []))
    st.write("Cited sources:", values.get("cited_ids", []))
    st.write("Graph path:", " → ".join(values.get("path", [])))

    approval = values.get("approval") or {}
    if approval.get("comment"):
        st.write("Approval comment:", approval["comment"])

    review = values.get("review") or {}
    if review.get("feedback"):
        st.write("Review feedback:", review["feedback"])

if snapshot.next:
    interrupt_info = snapshot.tasks[0].interrupts[0].value
    action = interrupt_info["pending_action"]

    st.warning("Approval needed - this action is simulated. ")
    st.write(action.get("details", "Review the proposed action. "))
    st.json(action)

    approve_col, reject_col = st.columns(2)

    comment = st.text_input("Approval comment (optional)")

    if approve_col.button("Approve simulated action"):
        graph.invoke(
            Command(resume={"approved": True, "comment": comment}),
            config,
        )
        st.rerun()
    if reject_col.button("Reject action"):
        graph.invoke(
           Command(resume={"approved": False, "comment": comment}),
            config,
        )
        st.rerun()