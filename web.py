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
    """Cho giao diện biết có những model nào để chọn."""
    if DEMO:
        return JSONResponse({"models": ["Model giả (demo)"], "questions": demo.get_questions()})

    try:
        models = await asyncio.to_thread(agent.list_models)
    except Exception as error:  # ví dụ: chưa mở Ollama
        print("Không lấy được danh sách model:", error)
        models = []
    return JSONResponse({"models": models or [agent.MODEL], "default": agent.MODEL})


async def chat(request):
    """Nhận lịch sử chat, chạy agent, gửi về từng tin nhắn mới ngay khi có."""
    data = await request.json()
    model = data.get("model") or agent.MODEL  # model người dùng chọn trên giao diện
    messages = [{"role": "system", "content": agent.SYSTEM_PROMPT}] + data["messages"]
    call_model = demo.call_fake_model if DEMO else agent.call_ollama

    async def send_steps():
        sent = len(messages)  # số tin nhắn giao diện đã có
        live = agent.new_live()  # chữ model đang viết dở
        last_text = ""

        # Cho agent chạy nền. run_agent tự thêm tin nhắn mới vào messages.
        task = asyncio.create_task(
            agent.run_agent(call_model, request.app.state.mcp, request.app.state.tools, messages, live, model)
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
                # Model vừa viết thêm chữ thì gửi bản tạm
                live_text = json.dumps({"live": live}, ensure_ascii=False) + "\n"
                if live_text != last_text:
                    yield live_text
                    last_text = live_text
            await task  # nếu agent bị lỗi thì lỗi hiện ra ở đây
        except Exception as error:  # ví dụ: chưa cài hoặc chưa mở Ollama
            print("Lỗi:", error)
            yield json.dumps({"error": str(error)}, ensure_ascii=False) + "\n"
        finally:
            # Người dùng đóng trang giữa chừng thì dừng cả agent lẫn model
            live["stop"] = True
            task.cancel()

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
