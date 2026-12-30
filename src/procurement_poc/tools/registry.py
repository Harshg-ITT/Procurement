from mcp.server.fastmcp import FastMCP
from procurement_poc.tools.approval_tools import register_approval_tools
from procurement_poc.tools.dependencies import ProcurementToolDependencies
from procurement_poc.tools.goods_receipt_tools import register_goods_receipt_tools
from procurement_poc.tools.identity_tools import register_identity_tools
from procurement_poc.tools.purchase_order_tools import register_purchase_order_tools
from procurement_poc.tools.requisition_tools import register_requisition_tools


def create_fastmcp_server(dependencies: ProcurementToolDependencies) -> FastMCP:
    server = FastMCP(
        "Procurement POC",
        instructions=(
            "Manage procurement requisitions, approvals, purchase orders and "
            "goods receipts. Every call acts as the signed-in user, and the "
            "server enforces that user's role. Call who_am_i to learn it."
        ),
    )
    register_identity_tools(server)
    register_requisition_tools(server, dependencies)
    register_approval_tools(server, dependencies)
    register_purchase_order_tools(server, dependencies)
    register_goods_receipt_tools(server, dependencies)
    return server
