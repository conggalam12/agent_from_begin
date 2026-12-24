"""Giao diện web cho agent.

    python web.py --demo   # model giả, không cần cài Ollama
    python web.py          # model thật chạy bằng Ollama

Sau đó mở http://127.0.0.1:8000
"""
import asyncio
import contextlib
import json
import sys
from pathlib import Path

import uvicorn  # uvicorn và starlette đã được cài sẵn cùng gói mcp
from starlette.applications import Starlette
from starlette.responses import FileResponse, JSONResponse, StreamingResponse
from starlette.routing import Route

import agent
import demo

DEMO = "--demo" in sys.argv
UI_FILE = Path(__file__).with_name("ui.html")


@contextlib.asynccontextmanager
async def lifespan(app):
    """Mở kết nối MCP khi web bật, tự đóng khi web tắt."""
    async with agent.connect_server() as mcp:
        app.state.mcp = mcp
        app.state.tools = await agent.get_tools(mcp)
        yield


async def home(request):
    """Trả về trang giao diện."""
    return FileResponse(UI_FILE)


async def info(request):
    """Cho giao diện biết đang dùng model nào."""
    if DEMO:
        return JSONResponse({"model": "Model giả (demo)", "questions": demo.get_questions()})
    return JSONResponse({"model": agent.MODEL})


async def chat(request):
    """Nhận lịch sử chat, chạy agent, gửi về từng tin nhắn mới ngay khi có."""
    history = (await request.json())["messages"]
    messages = [{"role": "system", "content": agent.SYSTEM_PROMPT}] + history
    call_model = demo.call_fake_model if DEMO else agent.call_ollama

    async def send_steps():
        sent = len(messages)  # số tin nhắn giao diện đã có

        # Cho agent chạy nền. run_agent tự thêm tin nhắn mới vào messages.
        task = asyncio.create_task(
            agent.run_agent(call_model, request.app.state.mcp, request.app.state.tools, messages)
        )
        try:
            finished = False
            while not finished:
                await asyncio.sleep(0.05)
                finished = task.done()
                # Có tin nhắn nào mới thì gửi ngay, mỗi tin nhắn là một dòng JSON
                while sent < len(messages):
                    yield json.dumps(messages[sent], ensure_ascii=False) + "\n"
                    sent += 1
            await task  # nếu agent bị lỗi thì lỗi hiện ra ở đây
        except Exception as error:  # ví dụ: chưa cài hoặc chưa mở Ollama
            print("Lỗi:", error)
            yield json.dumps({"error": str(error)}, ensure_ascii=False) + "\n"
        finally:
            task.cancel()  # người dùng đóng trang giữa chừng thì dừng agent

    return StreamingResponse(send_steps(), media_type="application/x-ndjson")


app = Starlette(
    routes=[
        Route("/", home),
        Route("/info", info),
        Route("/chat", chat, methods=["POST"]),
    ],
    lifespan=lifespan,
)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    uvicorn.run(app, host="127.0.0.1", port=8000)  # 127.0.0.1: chỉ máy bạn truy cập được
