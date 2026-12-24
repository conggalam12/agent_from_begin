# Mini Shop Agent

Dự án học tập: agent bán hàng dùng MCP và Ollama. Ưu tiên code **dễ hiểu cho người mới** hơn là ngắn gọn hay tối ưu.

## Lệnh thường dùng

```powershell
pip install "mcp>=2" ollama   # cài thư viện
python agent.py --demo        # chat trong terminal, model giả
python web.py --demo          # giao diện web, http://127.0.0.1:8000
python try_server.py          # xem kết quả thô MCP trả về
```

Bỏ `--demo` để dùng model thật (cần mở Ollama và đã `ollama pull` model ghi ở `MODEL` trong `agent.py`).

## Cấu trúc

- `server.py`: MCP server, chứa các tool và dữ liệu sản phẩm giả.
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
- Tin nhắn dùng định dạng của Ollama (`role`, `content`, `tool_calls`, `tool_name`).
- Trong `ui.html`, hiển thị chữ bằng `textContent`, không dùng `innerHTML`.

## Trước khi báo xong

1. Chạy `python agent.py --demo`, phải ra đủ 3 lần gọi tool và tổng 640000đ.
2. Nếu sửa giao diện, chạy `python web.py --demo` và gửi thử một câu hỏi.
3. Nếu đổi cách chạy hoặc thêm file, cập nhật `README.md`.

## Cách trả lời

- Trả lời bằng tiếng Việt, giải thích ngắn gọn, dễ hiểu.
