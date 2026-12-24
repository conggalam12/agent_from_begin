"""Agent đơn giản = model + tool + vòng lặp.

    python agent.py --demo   # model giả, không cần cài Ollama
    python agent.py          # model thật chạy bằng Ollama
"""
import asyncio
import json
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

MODEL = "qwen2.5:7b"  # đổi thành model bạn đã tải (model phải hỗ trợ tool)
MAX_STEPS = 6         # số vòng tối đa, để agent không lặp mãi
SYSTEM_PROMPT = (
    "Bạn là trợ lý bán hàng, trả lời ngắn gọn bằng tiếng Việt. "
    "Luôn dùng tool để lấy thông tin, không tự bịa số liệu."
)


# ---------- 1. Gọi model ----------
# Cả 2 hàm đều nhận (messages, tools) và trả về 1 tin nhắn dạng dict.

def call_ollama(messages, tools):
    """Gọi model thật qua Ollama."""
    import ollama  # import ở đây để chạy --demo không cần cài ollama

    response = ollama.chat(model=MODEL, messages=messages, tools=tools)
    return response.message.model_dump(exclude_none=True)


def call_fake_model(messages, tools):
    """Model giả: trả lời theo kịch bản viết sẵn, để bạn xem vòng lặp chạy."""
    results = []  # kết quả các tool đã chạy cho câu hỏi mới nhất
    for message in messages:
        if message["role"] == "user":
            results = []
        if message["role"] == "tool":
            results.append(message["content"])

    script = [
        ("search_products", {"keyword": "áo sơ mi"}),
        ("check_stock", {"product_id": 2, "size": "M"}),
        ("calculate_total", {"product_id": 2, "quantity": 2}),
    ]

    if len(results) < len(script):  # còn bước chưa làm -> xin gọi tool
        name, arguments = script[len(results)]
        tool_call = {"function": {"name": name, "arguments": arguments}}
        return {"role": "assistant", "content": "", "tool_calls": [tool_call]}

    # đã đủ thông tin -> trả lời
    stock = json.loads(results[1])["available"]
    total = json.loads(results[2])["total"]
    answer = f"Áo sơ mi xanh size M còn {stock} chiếc. Mua 2 chiếc hết {total}đ."
    return {"role": "assistant", "content": answer}


# ---------- 2. Vòng lặp agent ----------

async def run_agent(call_model, mcp, tools, messages):
    """Lặp: hỏi model -> chạy tool model yêu cầu -> đưa kết quả lại cho model."""
    for step in range(1, MAX_STEPS + 1):
        # SUY NGHĨ: model đọc cả cuộc hội thoại rồi quyết định
        # (to_thread: chạy ở luồng phụ, để giao diện web không bị đứng khi chờ model)
        reply = await asyncio.to_thread(call_model, messages, tools)
        messages.append(reply)

        # Model không xin tool nữa -> đây là câu trả lời cuối, thoát vòng lặp
        if not reply.get("tool_calls"):
            return reply["content"]

        for tool_call in reply["tool_calls"]:
            name = tool_call["function"]["name"]
            arguments = tool_call["function"]["arguments"]

            # HÀNH ĐỘNG: model chỉ "xin", code của mình mới là người chạy tool
            print(f"  [vòng {step}] gọi tool: {name} {arguments}")
            result = await mcp.call_tool(name, arguments)

            texts = []
            for block in result.content:
                texts.append(block.text)
            text = "\n".join(texts) or "không tìm thấy gì"
            print(f"  [vòng {step}] kết quả : {' '.join(text.split())}")

            # QUAN SÁT: ghi kết quả vào hội thoại để vòng sau model đọc được
            messages.append({"role": "tool", "tool_name": name, "content": text})

    answer = "Xin lỗi, mình chưa xử lý được yêu cầu này."
    messages.append({"role": "assistant", "content": answer})
    return answer


# ---------- 3. Kết nối MCP ----------

def connect_server():
    """Chạy server.py và kết nối tới nó."""
    server_file = str(Path(__file__).with_name("server.py"))
    return Client(StdioServerParameters(command=sys.executable, args=[server_file]))


async def get_tools(mcp):
    """Hỏi server: "bạn có những tool nào?" rồi đổi sang định dạng Ollama hiểu."""
    tools = []
    for tool in (await mcp.list_tools()).tools:
        tools.append({
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.input_schema,
            },
        })
        print("Tool có sẵn:", tool.name)
    return tools


# ---------- 4. Chương trình chính (chat trong terminal) ----------

async def main():
    demo = "--demo" in sys.argv
    call_model = call_fake_model if demo else call_ollama

    async with connect_server() as mcp:
        tools = await get_tools(mcp)

        # messages là "trí nhớ" của agent
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        # Vòng lặp chat: mỗi lượt là một câu hỏi của bạn
        while True:
            if demo:
                question = "Mua 2 áo sơ mi size M thì còn hàng không, hết bao nhiêu tiền?"
                print("\nBạn:", question)
            else:
                question = input("\nBạn (Enter để thoát): ").strip()
                if not question:
                    break

            messages.append({"role": "user", "content": question})
            answer = await run_agent(call_model, mcp, tools, messages)
            print("Agent:", answer)

            if demo:  # demo chỉ hỏi 1 câu
                break


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # để Windows in được tiếng Việt
    asyncio.run(main())
