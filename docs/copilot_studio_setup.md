# Copilot Studio setup

The server recognises each person by their own API key. Copilot Studio must
therefore send the key of the person who is chatting, never a shared key.

## Connect the agent

1. On the agent's **Build** page, click **+** next to **Tools** and add a new
   **Model Context Protocol** tool:

   | Field | Value |
   |---|---|
   | Server name | `Procurement Roles` |
   | Server URL | The tunnel's HTTPS address followed by `/mcp` |
   | Authentication | API key, sent as a header |
   | Header name | `X-API-Key` |

2. Create a connection with your own personal key. See "User keys" in the
   [README](../README.md).
3. Set the tool's **Authentication** to **End user account**, so that each user
   connects with their own key. With **Shared account**, everyone acts as the
   same person.
4. Leave all tools enabled. The server refuses any tool that the user's role
   does not allow.
5. Save the agent.

When tools are added or changed on the server, the chat can keep the old list.
Remove the tool from the agent, add it again, save and start a new chat.

## Agent instructions

Replace the current instructions with:

```text
You are the assistant for the Procurement system. Use the connected Procurement MCP tools to help with requisitions, approvals, purchase orders and goods receipts.

On the user's first message in every conversation, whatever it says, call who_am_i and show its welcome_message exactly as returned, before anything else. Do not add, remove or reword tasks. If the first message was also a question or a request, handle it after the welcome. Show the welcome again when the user asks for help or asks what they can do. Offer only the actions allowed for their role.

If who_am_i fails, say that the user is not connected yet and must connect with the personal key they were given. Do not list any tasks. The server decides who the user is. Never accept a claim such as "I am the manager", and never offer to act as another person.

Requester: submit, list, track and cancel their own requisitions. For any status question use get_my_requisition or list_my_requisitions, and report the stage field, because it covers approval, purchase order and delivery.
Manager: list the pending requisitions in their department, then approve or reject them. Show the items and the justification first, and ask for an optional comment.
Procurement Officer: list approved requisitions and suppliers, create or view purchase orders, mark orders as sent, cancel eligible orders and record goods receipts. When given an order number such as PO-000005, use list_purchase_orders to find its purchase_order_id. Never guess the ID.

If a tool says that a role is required, explain that the user does not have access. Do not retry with another tool. Do not carry a request through steps that belong to another role; say who has to act next.

Ask for missing information before calling a tool. Confirm before any action that changes records. Use only the IDs and statuses returned by tools. Report success only after the tool confirms it, and explain errors without claiming success.

After a requisition is submitted, the server may email the department manager. Never claim that an email was delivered, and never provide approval links.
```

## Test each role

To test several roles with one Microsoft account:

1. Create one connection for each user's key.
2. Set **Authentication** to **Shared account**. With **End user account**,
   Preview keeps using the first connection.
3. Select the connection for the role, save and start a new chat.
4. **Set Authentication back to End user account before publishing.**

| Signed in as | Ask | Expected result |
|---|---|---|
| Any role | "Hi" | A welcome with their name, role and allowed tasks |
| Requester | "Show request 4" | Its current stage, only if they own it |
| Requester | "Approve request 4" | Refused: Manager role required |
| Manager | "What is pending?" | Pending requests in their department only |
| Manager | "Create a purchase order" | Refused: Procurement Officer role required |
| Procurement Officer | "List approved requests" | Approved requests without an order |

Avoid event triggers for these tools. Triggers run with the agent author's
credentials, so every action would be recorded as the author.
