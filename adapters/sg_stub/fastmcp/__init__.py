"""Minimal stand-in for fastmcp so that Symbolic Guardrails' tool module can be imported offline.
Only the decorator is needed: tools are called as plain Python functions; no MCP server is started."""
class FastMCP:
    def __init__(self, *a, **k):
        pass

    def tool(self, *a, **k):
        if a and callable(a[0]) and not k:
            return a[0]
        return lambda f: f
