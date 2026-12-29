from typing import TypedDict
from fastapi import FastAPI
from pydantic import BaseModel
from langgraph.graph import StateGraph, START, END
from langchain_ollama import ChatOllama
from mcp_server import get_employee_info, check_ticket_status, create_support_ticket

app = FastAPI(title="Enterprise Multi-Agent MCP API")
llm = ChatOllama(model="llama3.2", temperature=0.1)


class AgentState(TypedDict):
    query: str
    role: str
    approved: bool
    tool_name: str
    tool_result: dict
    final_response: str


def router_node(state: AgentState) -> dict:
    """Decide which MCP tool to call based on user intent."""
    q = state["query"].lower()
    if "employee" in q or "e101" in q or "e102" in q:
        return {"tool_name": "get_employee_info"}
    elif "create" in q or "new ticket" in q:
        return {"tool_name": "create_support_ticket"}
    elif "ticket" in q or "t-1001" in q or "t-1002" in q:
        return {"tool_name": "check_ticket_status"}
    return {"tool_name": "none"}


def tool_executor_node(state: AgentState) -> dict:
    """Execute the selected MCP tool with role-based access control + HITL."""
    tool = state["tool_name"]
    q = state["query"].upper()

    if tool == "get_employee_info":
        emp_id = "E102" if "E102" in q else "E101"
        return {"tool_result": get_employee_info(emp_id)}

    if tool == "check_ticket_status":
        ticket_id = "T-1002" if "T-1002" in q else "T-1001"
        return {"tool_result": check_ticket_status(ticket_id)}

    if tool == "create_support_ticket":
        if state["role"] != "admin":
            return {"tool_result": {"error": "Access denied: admin role required to create tickets."}}
        return {"tool_result": create_support_ticket(state["query"], approved=state["approved"])}

    return {"tool_result": {"info": "No internal MCP tool needed."}}


def responder_node(state: AgentState) -> dict:
    """Summarize the MCP tool result clearly for the user."""
    prompt = (
        f"User Query: {state['query']}\n"
        f"Tool Used: {state['tool_name']}\n"
        f"Tool Output: {state['tool_result']}\n\n"
        "Give a clear, concise 1-2 sentence response."
    )
    reply = llm.invoke(prompt).content
    return {"final_response": reply}


workflow = StateGraph(AgentState)
workflow.add_node("router", router_node)
workflow.add_node("executor", tool_executor_node)
workflow.add_node("responder", responder_node)
workflow.add_edge(START, "router")
workflow.add_edge("router", "executor")
workflow.add_edge("executor", "responder")
workflow.add_edge("responder", END)
agent_graph = workflow.compile()


class QueryRequest(BaseModel):
    query: str
    role: str = "viewer"      # "viewer" or "admin"
    approved: bool = False    # Human-in-the-loop approval for write actions


@app.get("/health")
def health():
    return {"status": "ok", "service": "enterprise-mcp-multi-agent"}


@app.post("/query")
def run_agent(req: QueryRequest):
    result = agent_graph.invoke({
        "query": req.query,
        "role": req.role,
        "approved": req.approved,
        "tool_name": "",
        "tool_result": {},
        "final_response": "",
    })
    return {
        "tool_used": result["tool_name"],
        "tool_result": result["tool_result"],
        "response": result["final_response"],
    }