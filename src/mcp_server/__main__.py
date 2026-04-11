"""python -m src.mcp_server --transport stdio|sse"""

from __future__ import annotations

import argparse
import os


def main() -> None:
    parser = argparse.ArgumentParser(description="Anvaya MCP server")
    parser.add_argument(
        "--transport",
        choices=("stdio", "sse"),
        default=os.environ.get("ANVAYA_MCP_TRANSPORT", "stdio"),
    )
    parser.add_argument("--host", default=os.environ.get("FASTMCP_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("FASTMCP_PORT", "8765")))
    args = parser.parse_args()

    if args.transport == "stdio":
        from src.mcp_server.server import run_stdio

        run_stdio()
    else:
        from src.mcp_server.server import run_sse

        run_sse(host=args.host, port=args.port)


if __name__ == "__main__":
    main()
