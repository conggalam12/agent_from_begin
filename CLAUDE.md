# Mini Shop Agent

Dự án học tập: agent bán hàng dùng MCP và Ollama. Ưu tiên code **dễ hiểu cho người mới** hơn là ngắn gọn hay tối ưu.

## Lệnh thường dùng

```powershell
pip install "mcp>=2" ollama   # cài thư viện
pip install ddgs              # chỉ cần cho tool search_web
python agent.py --demo        # chat trong terminal, model giả
python web.py --demo          # giao diện web, http://127.0.0.1:8000
python try_server.py          # xem kết quả thô MCP trả về
python rag.py "câu hỏi"       # thử riêng phần tìm tài liệu
```

Bỏ `--demo` để dùng model thật (cần mở Ollama và đã `ollama pull` model ghi ở `MODEL` trong `agent.py`).

## Cấu trúc

- `server.py`: MCP server, chứa các tool đọc/ghi `db.json`.
- `db.json`: database, gồm `products` và `orders`.
- `rag.py`: RAG, tìm đoạn liên quan trong `docs/*.md` (chính sách, giao hàng, chọn size...).
- `demo.py`: model giả và các kịch bản demo (`DEMOS`).
- `agent.py`: gọi model, vòng lặp agent (`run_agent`), chat trong terminal.
- `web.py`: web server, dùng lại các hàm của `agent.py`.
- `ui.html`: toàn bộ giao diện (HTML, CSS, JS trong một file).

## Quy tắc code

- Tên biến, tên hàm bằng tiếng Anh. Chú thích và chữ trên giao diện bằng tiếng Việt.
- Dùng cú pháp đơn giản: vòng `for`, `if` thông thường; tránh comprehension lồng nhau và class không cần thiết.
- Không thêm thư viện hay framework mới (LangChain, React...) nếu chưa hỏi tôi.
- Logic của agent chỉ nằm trong `agent.py`, không chép lại sang `web.py`.

## Lưu ý

- Không dùng `print()` trong `server.py`: stdout là kênh giao tiếp MCP.
- Thêm tool mới: chỉ cần thêm hàm có `@mcp.tool()`, kiểu tham số và docstring rõ ràng. Không phải sửa `agent.py`.
- Chỉ `server.py` được đọc/ghi `db.json`. Tool nào ghi thì phải kiểm tra tham số trước, có lỗi thì trả về `{"error": ...}`.
- Demo số 5 ghi thật vào `db.json`. Chạy thử xong thì khôi phục file.
- Số liệu (giá, tồn kho, đơn hàng) lấy bằng tool. Kiến thức dạng văn bản để trong `docs/` cho RAG, không viết vào code hay prompt.
- `search_tavily` và `search_web` chỉ dành cho kiến thức chung mà `docs/` không có, không dùng cho giá hay chính sách cửa hàng.
- API key của Tavily nằm trong `.env` (`TAVILY_API_KEY=...`), `server.py` đọc bằng `read_env`. Không in ra hay chép key này vào code, log, câu trả lời.
- RAG chạy một lần ở đầu `run_agent`, thêm một tin nhắn `system` ngay sau câu hỏi.
- Hàm gọi model nhận `(messages, tools, live, model)`. `model` là tên model người dùng đang chọn, không dùng thẳng `MODEL` (chỉ là mặc định). `live` chứa chữ đang viết dở để web hiện ngay, đặt `live["stop"] = True` để dừng.
- Tin nhắn dùng định dạng của Ollama (`role`, `content`, `tool_calls`, `tool_name`).
- Trong `ui.html`, hiển thị chữ bằng `textContent`, không dùng `innerHTML`.

## Trước khi báo xong

1. Chạy `"1","" | python agent.py --demo` (chọn demo số 1), phải ra đủ 3 lần gọi tool và tổng 640000đ.
2. Nếu sửa giao diện, chạy `python web.py --demo` và gửi thử một câu hỏi.
3. Nếu đổi cách chạy hoặc thêm file, cập nhật `README.md`.

## Cách trả lời

- Trả lời bằng tiếng Việt, giải thích ngắn gọn, dễ hiểu.
