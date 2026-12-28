from mcp.server.fastmcp import FastMCP
from procurement_poc.mcp_approval_tools import register_approval_tools
from procurement_poc.mcp_goods_receipt_tools import register_goods_receipt_tools
from procurement_poc.mcp_purchase_order_tools import register_purchase_order_tools
from procurement_poc.mcp_requisition_tools import register_requisition_tools
from procurement_poc.mcp_tool_dependencies import ProcurementToolDependencies


def create_fastmcp_server(dependencies: ProcurementToolDependencies) -> FastMCP:
    server = FastMCP(
        "Procurement POC",
        instructions=(
            "Manage demo procurement requisitions, approvals, purchase orders, "
            "and goods receipts. Use only the configured demo identities."
        ),
    )
    register_requisition_tools(server, dependencies)
    register_approval_tools(server, dependencies)
    register_purchase_order_tools(server, dependencies)
    register_goods_receipt_tools(server, dependencies)
    return server
