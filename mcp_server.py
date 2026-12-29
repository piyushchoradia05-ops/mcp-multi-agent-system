from mcp.server.mcpserver import MCPServer

mcp = MCPServer("enterprise-tools-server")

# Mock internal enterprise data
EMPLOYEES = {
    "E101": {"name": "Aarav Sharma", "role": "Cloud Engineer", "team": "Infra"},
    "E102": {"name": "Neha Verma", "role": "ML Engineer", "team": "AI Platform"},
}

TICKETS = {
    "T-1001": {"status": "Open", "summary": "EC2 CPU spike in ap-south-1"},
    "T-1002": {"status": "Resolved", "summary": "IAM role update for Lambda"},
}


@mcp.tool()
def get_employee_info(employee_id: str) -> dict:
    """Look up an employee record by ID (read-only)."""
    return EMPLOYEES.get(employee_id.upper(), {"error": "Employee not found"})


@mcp.tool()
def check_ticket_status(ticket_id: str) -> dict:
    """Check the current status of an IT support ticket (read-only)."""
    return TICKETS.get(ticket_id.upper(), {"error": "Ticket not found"})


@mcp.tool()
def create_support_ticket(summary: str, approved: bool = False) -> dict:
    """Create a new support ticket (write action; requires human approval)."""
    if not approved:
        return {
            "status": "PENDING_APPROVAL",
            "message": "State-changing action blocked pending human-in-the-loop approval.",
            "summary": summary,
        }
    new_id = f"T-{1001 + len(TICKETS)}"
    TICKETS[new_id] = {"status": "Open", "summary": summary}
    return {"status": "CREATED", "ticket_id": new_id, "summary": summary}


if __name__ == "__main__":
    mcp.run()
