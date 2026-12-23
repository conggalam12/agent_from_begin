"""Gọi thử server.py và in ra những gì MCP trả về. Không cần model.

    python try_server.py
"""
import asyncio
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters


def show(title, result):
    print(f"\n========== {title} ==========")
    print(result.model_dump_json(indent=2, exclude_none=True))  # in nguyên kết quả dạng JSON


async def main():
    server_file = str(Path(__file__).with_name("server.py"))
    server = StdioServerParameters(command=sys.executable, args=[server_file])

    async with Client(server) as mcp:
        # 1. Server có những tool nào?
        show("list_tools", await mcp.list_tools())

        # 2. Gọi từng tool. Bạn có thể đổi tham số rồi chạy lại.
        show("search_products", await mcp.call_tool("search_products", {"keyword": "áo"}))
        show("check_stock", await mcp.call_tool("check_stock", {"product_id": 2, "size": "M"}))
        show("calculate_total", await mcp.call_tool("calculate_total", {"product_id": 2, "quantity": 2}))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(main())
