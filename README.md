# Học làm Agent từ con số 0

## Agent là gì?

**Model (LLM)** chỉ biết đọc chữ và viết chữ. Nó không biết cửa hàng của bạn còn bao nhiêu áo.

**Agent = Model + Tool + Vòng lặp**

| Thành phần | Ví dụ đời thường | Trong code |
|---|---|---|
| Model | Bộ não: nghĩ xem cần làm gì | `call_ollama` trong `agent.py` |
| Tool | Tay chân: tra kho, tính tiền | các hàm trong `server.py` |
| RAG | Mở sách tra cứu trước khi trả lời | `rag.py` và thư mục `docs/` |
| Vòng lặp | Làm xong một việc thì nghĩ tiếp | `run_agent` trong `agent.py` |
| `messages` | Cuốn sổ ghi nhớ | một list trong Python |

Điều quan trọng nhất: **model không tự chạy tool**. Nó chỉ nói "tôi muốn gọi hàm này với tham số này". Code của bạn mới là người chạy, rồi báo kết quả lại.

## Sơ đồ

```text
  Bạn  <-->  agent.py  <-->  Ollama (model)
                |
                +--->  rag.py  <-->  docs/ (tài liệu)
                |
                |  MCP
                v
             server.py (tool)  <-->  db.json (dữ liệu)
```

**MCP** là một "ổ cắm chuẩn" để nối agent với tool. Tool nằm ở chương trình riêng, nên agent khác cũng dùng lại được.

## Cài đặt

### Bước 1: Cài thư viện Python (cần Python 3.10 trở lên)

```powershell
pip install "mcp>=2" ollama
```

### Bước 2: Chạy thử không cần model

```powershell
python agent.py --demo
```

`--demo` dùng một model **giả** trả lời theo kịch bản. Tool vẫn chạy thật và đọc/ghi `db.json` thật. Đây là cách dễ nhất để nhìn vòng lặp.

Chương trình hiện danh sách câu hỏi, bạn gõ số để chọn:

| Số | Demo | Xem được điều gì |
|---|---|---|
| 1 | Mua 2 áo sơ mi | Dùng 3 tool nối tiếp nhau |
| 2 | Cửa hàng có gì? | Tool không cần tham số |
| 3 | Món dưới 200 nghìn | Lọc dữ liệu theo giá |
| 4 | Áo khoác size L | Hết hàng, gợi ý size khác |
| 5 | Đặt áo cho Lan | **Ghi** vào database |
| 6 | Xem đơn hàng số 1 | Đọc bảng đơn hàng |
| 7 | Đặt 100 quần jean | Tool từ chối vì không đủ hàng |
| 8 | Đổi trả trong mấy ngày? | **RAG**, không cần tool |
| 9 | Phí ship ngoại tỉnh | RAG |
| 10 | Áo polo và đổi trả | RAG **và** tool cùng lúc |
| 11 | Xu hướng mùa đông | Tìm trên **mạng** (cần `pip install ddgs`) |
| 12 | Màu sắc thịnh hành | Tìm trên mạng bằng **Tavily** (cần API key) |

Các kịch bản nằm trong `demo.py`.

### Bước 3: Cài Ollama để dùng model thật

Tải và cài Ollama tại <https://ollama.com/download>, rồi mở terminal mới và tải model (khoảng 4–5 GB):

```powershell
ollama pull qwen2.5:7b
```

### Bước 4: Chat với agent

```powershell
python agent.py
```

Gõ câu hỏi, ví dụ `Áo sơ mi size L còn không?`. Nhấn Enter khi để trống để thoát.

**Máy yếu?** Tải model nhỏ hơn (`ollama pull llama3.2`), rồi sửa dòng `MODEL = ...` ở đầu `agent.py`. Model nhỏ hay chọn sai tool hơn. Model phải [hỗ trợ tool](https://ollama.com/search?c=tools).

### Chọn model nào?

Agent cần model **biết gọi tool**. Không phải model nào ghi "tools" cũng gọi tốt:

| Model | Nhận xét |
|---|---|
| `deepseek-r1:14b` | Suy luận dài, nhưng khi thử với dự án này **không gọi tool lần nào** và tự bịa sản phẩm |
| `qwen3:14b` | Nên thử: vừa suy luận vừa được thiết kế để gọi tool |
| `qwen2.5:7b` | Nhẹ hơn, không có phần suy luận |

**Thêm model mới:** chạy `ollama pull <tên model>` trên máy chạy Ollama.

**Chuyển model khi đang chạy** (không cần sửa code hay khởi động lại):

- Trên web: chọn ở menu phía trên khung chat. Vừa `pull` model mới thì tải lại trang để thấy nó. Mỗi câu trả lời ghi tên model đã dùng, nên bạn hỏi cùng một câu với hai model để so sánh.
- Trong terminal: gõ `/model` rồi chọn số.

Danh sách chỉ hiện các model mà Ollama ghi là biết gọi tool. Model dùng lúc đầu là dòng `MODEL` trong `agent.py`.

Cách kiểm tra: hỏi "Áo polo size L còn không?". Khung suy nghĩ phải ghi "dùng ... tool". Nếu không có thì câu trả lời không dựa trên `db.json`.

### Bước 5: Chat bằng giao diện web

```powershell
python web.py --demo
```

Mở <http://127.0.0.1:8000>. Bỏ `--demo` để dùng model thật. Nhấn `Ctrl+C` trong terminal để tắt.

```text
ui.html (trình duyệt)  --câu hỏi + lịch sử-->  web.py  -->  run_agent trong agent.py
                       <---từng bước một-----
```

- `web.py` chỉ là "người đưa thư", vòng lặp agent vẫn là hàm `run_agent`.
- Khi agent đang làm, bạn thấy "Đang suy nghĩ" kèm số giây và từng tool được gọi. Làm xong, khung này thu gọn lại, bấm vào để xem lại.
- `web.py` gửi mỗi tin nhắn mới về ngay khi có, nên giao diện hiện được từng bước thật của agent.
- Model có khả năng suy luận (ví dụ `qwen3`, `deepseek-r1`) thì phần suy nghĩ hiện ra từng chữ trong khung này, câu trả lời cũng vậy.
- Model giả nghỉ 1 giây mỗi vòng cho dễ nhìn, sửa `THINK_SECONDS` trong `demo.py` nếu muốn nhanh hơn.
- Lịch sử chat lưu trong trình duyệt của bạn.
- Muốn đổi màu, sửa các dòng `--bg`, `--sidebar`, `--primary` ở đầu `ui.html`.
- Menu ở góc trên bên phải để đổi hiệu ứng nền: tuyết, hoa anh đào, lá thu, mưa, bong bóng, sao, hoặc tắt. Trình duyệt nhớ lựa chọn của bạn. Muốn đổi số hạt, tốc độ hay thêm hiệu ứng, sửa `EFFECTS` trong `ui.html`.

## Khi chạy thì chuyện gì xảy ra?

### 1. Khởi động

1. `agent.py` tự chạy `server.py` (bạn không cần mở server riêng).
2. Agent hỏi server: "Bạn có tool gì?" (`list_tools`).
3. Server trả về tên, mô tả và tham số của các tool.
4. Agent tạo `messages`, ban đầu chỉ có lời dặn (`system`).

### 2. Bạn đặt câu hỏi

> Mua 2 áo sơ mi size M thì còn hàng không, hết bao nhiêu tiền?

Câu hỏi được thêm vào `messages`. RAG tìm tài liệu liên quan (câu này không có), rồi vòng lặp bắt đầu.

### 3. Vòng lặp

Mỗi vòng gồm 3 việc:

```text
SUY NGHĨ  -> gửi messages + danh sách tool cho model
HÀNH ĐỘNG -> nếu model xin gọi tool, code chạy tool đó
QUAN SÁT  -> ghi kết quả vào messages, quay lại SUY NGHĨ
```

Với câu hỏi trên:

| Vòng | Model quyết định | Kết quả nhận được |
|---|---|---|
| 1 | gọi `search_products("áo sơ mi")` | áo mã số 2, giá 320000 |
| 2 | gọi `check_stock(2, "M")` | còn 2 chiếc |
| 3 | gọi `calculate_total(2, 2)` | tổng 640000 |
| 4 | đủ thông tin, **trả lời** | thoát vòng lặp |

Model thật có thể đi theo thứ tự khác, hoặc gọi nhiều tool trong một vòng.

### 4. Khi nào vòng lặp dừng?

- Model trả lời mà **không** xin gọi tool nữa, hoặc
- Đã chạy đủ `MAX_STEPS` vòng (phòng trường hợp model lặp mãi).

### 5. Có 2 vòng lặp lồng nhau

```text
Vòng chat (trong main):        mỗi lượt = 1 câu hỏi của bạn
  └─ Vòng agent (run_agent):   mỗi lượt = 1 lần hỏi model
```

`messages` được giữ qua các câu hỏi, nên bạn hỏi tiếp "còn size L thì sao?" agent vẫn hiểu đang nói về áo nào.

## Database `db.json`

Đây là một file JSON bình thường, có 2 "bảng":

- `products`: sản phẩm, giá và tồn kho (`stock`) của từng size.
- `orders`: các đơn hàng đã đặt.

| Tool | Việc làm | Với database |
|---|---|---|
| `list_products` | liệt kê sản phẩm | đọc |
| `search_products` | tìm theo tên | đọc |
| `find_cheap_products` | tìm theo giá | đọc |
| `check_stock` | xem tồn kho | đọc |
| `calculate_total` | tính tiền | đọc |
| `get_order` | xem đơn hàng | đọc |
| `create_order` | đặt hàng, trừ tồn kho | **đọc và ghi** |

Thử ngay: mở `db.json`, chạy demo số 5, rồi mở lại file. Áo thun trắng size M giảm 1 và có thêm một đơn trong `orders`.

- Model **không** đụng trực tiếp vào `db.json`, nó chỉ làm được những gì tool cho phép.
- `create_order` tự kiểm tra tồn kho trước khi ghi, vì model có thể đưa tham số sai.
- Sửa tay `db.json` lúc nào cũng được, không cần khởi động lại. Muốn làm lại từ đầu thì xóa các đơn mới và sửa lại số tồn kho.
- File JSON chỉ hợp để học. Khi có nhiều người dùng cùng lúc, hãy dùng database thật như SQLite.

## RAG: cho agent đọc tài liệu

Tool lấy được **số liệu** trong `db.json`. Còn câu hỏi như "đổi trả trong mấy ngày?" thì câu trả lời nằm trong **văn bản**. RAG giúp agent đọc văn bản đó.

**RAG = tìm đoạn tài liệu liên quan, rồi đưa cho model đọc trước khi trả lời.** Giống như cho học sinh mở sách đúng trang khi làm bài.

Toàn bộ nằm trong `rag.py`, gồm 3 bước:

| Bước | Hàm | Việc làm |
|---|---|---|
| 1. Cắt | `load_chunks` | Cắt các file trong `docs/` thành từng đoạn nhỏ |
| 2. Tìm | `search` | Chấm điểm từng đoạn, lấy tối đa 2 đoạn điểm cao nhất |
| 3. Ghép | `build_context` | Ghép các đoạn thành một tin nhắn đưa vào `messages` |

Chạy thử riêng phần tìm kiếm:

```powershell
python rag.py "Phí ship bao nhiêu?"
```

### RAG khác tool ở chỗ nào?

| | Tool | RAG |
|---|---|---|
| Dữ liệu | Số liệu trong `db.json` | Văn bản trong `docs/` |
| Ai quyết định dùng? | Model xin gọi | Code tự tìm trước mỗi câu hỏi |
| Khi nào chạy? | Trong vòng lặp, có thể nhiều lần | Một lần, trước vòng lặp |
| Ví dụ | Áo polo size L còn mấy chiếc? | Được đổi trả trong mấy ngày? |

Demo số 10 dùng cả hai trong một câu hỏi.

### Thêm tài liệu của bạn

Tạo file `.md` mới trong `docs/`: dòng đầu là tiêu đề (`# ...`), các đoạn cách nhau một dòng trống. Không cần sửa code hay khởi động lại.

### Hai cách tìm

- **Theo từ giống nhau** (mặc định): không cần cài gì. Nhược điểm: hỏi "gửi lại hàng" sẽ không ra đoạn "đổi trả", và đôi khi lấy nhầm đoạn chỉ vì trùng từ (thử demo số 4).
- **Theo ý nghĩa** (embedding): hiểu được các từ gần nghĩa. Cần Ollama, chạy `ollama pull bge-m3`, rồi đổi `USE_EMBEDDING = True` trong `rag.py`.

Lấy nhầm hoặc bỏ sót đoạn thì chỉnh `MIN_WORD_SCORE` (hoặc `MIN_EMBEDDING_SCORE`).

## Tìm trên mạng khi `docs/` không có

Tool `search_web` trong `server.py` dùng thư viện `ddgs` để tìm trên internet (miễn phí, không cần tài khoản). Cài thêm:

```powershell
pip install ddgs
```

Phần chính chỉ có mấy dòng:

```python
@mcp.tool()
def search_web(query: str) -> dict:
    """Tìm trên mạng kiến thức chung như xu hướng... Chỉ dùng khi tài liệu của cửa hàng không có."""
    rows = DDGS(timeout=10).text(query, max_results=3)
    ...
```

Agent chọn nguồn thông tin như sau:

```text
Câu hỏi
  ├─ Giá, tồn kho, đơn hàng            -> tool đọc db.json
  ├─ Đổi trả, giao hàng, cửa hàng...   -> RAG đọc docs/
  └─ Kiến thức chung, docs/ không có   -> tool search_tavily, lỗi thì search_web
```

### Thêm Tavily (có API key)

Tool `search_tavily` cũng tìm trên mạng, nhưng dùng dịch vụ [Tavily](https://tavily.com) làm riêng cho AI agent. Miễn phí 1.000 credit mỗi tháng, mỗi lần tìm tốn 1 credit. Không phải cài thêm thư viện.

1. Đăng ký ở [app.tavily.com](https://app.tavily.com) và chép API key (bắt đầu bằng `tvly-`).
2. Mở file `.env` (cùng thư mục với `server.py`, chưa có thì tạo mới), thêm dòng dưới đây rồi lưu lại. Không cần chạy lại agent.

   ```text
   TAVILY_API_KEY=key-của-bạn
   ```

3. Chạy demo số 12.

Đừng ghi key vào code, và đừng gửi `.env` cho người khác hay đưa lên GitHub. Chưa có key thì tool báo lỗi và model được dặn chuyển sang `search_web`.

**Ai quyết định "docs không có"?** RAG chạy trước. Nếu không tìm ra đoạn nào phù hợp, model không nhận được tài liệu, và lời dặn trong `SYSTEM_PROMPT` cùng mô tả của tool bảo nó tìm trên mạng. Vì vậy cần model biết gọi tool.

Lưu ý:

- Câu tìm kiếm được gửi ra internet, đừng để tên hay số điện thoại khách trong đó.
- Nội dung trên mạng có thể sai, nên agent được dặn ghi kèm link nguồn.
- `ddgs` không phải dịch vụ chính thức, tìm quá nhiều lần liên tục có thể bị chặn tạm thời.
- Chính sách của cửa hàng thì không tìm trên mạng, tránh trả lời theo chính sách của shop khác.

## `messages` trông như thế nào?

Sau vòng 1, cuốn sổ ghi nhớ có dạng:

```python
[
    {"role": "system", "content": "Bạn là trợ lý bán hàng..."},
    {"role": "user", "content": "Mua 2 áo sơ mi size M..."},
    {"role": "assistant", "content": "", "tool_calls": [...]},           # model xin gọi tool
    {"role": "tool", "tool_name": "search_products", "content": "..."},  # kết quả tool
]
```

Model không tự nhớ gì cả. Mỗi vòng, ta gửi lại **toàn bộ** list này.

## Đọc code theo thứ tự nào?

1. `server.py`: tool chỉ là hàm Python có thêm `@mcp.tool()`.
2. `agent.py`, phần 1: `call_ollama`, gọi model.
3. `agent.py`, phần 2: `run_agent`, **phần quan trọng nhất**.
4. `agent.py`, phần 3 và 4: kết nối MCP, rồi `main` ghép mọi thứ lại.
5. `rag.py`: tìm tài liệu.
6. `demo.py`: các kịch bản demo và model giả.
7. `web.py` và `ui.html`: giao diện web (đọc sau cùng).

`async` / `await` xuất hiện vì thư viện MCP yêu cầu. Cứ hiểu `await` là "đợi việc này làm xong rồi chạy tiếp".

## Bài tập (từ dễ đến khó)

1. Thêm một sản phẩm mới vào `db.json`, rồi chạy demo số 2 để thấy nó.
2. Đặt `MAX_STEPS = 2`, chạy demo số 1 và xem chuyện gì xảy ra.
3. Thêm tool `cancel_order(order_id)` vào `server.py`: xóa đơn và cộng lại tồn kho. Không cần sửa `agent.py`, agent tự thấy tool mới. Sau đó thêm một demo cho nó trong `demo.py`.
4. Thêm `print(messages)` trong `run_agent` để xem cuốn sổ dài dần ra.
5. Thêm một file vào `docs/` (ví dụ gợi ý phối đồ theo mùa) rồi chạy `python rag.py` để xem có tìm ra không.
6. Sửa mô tả của `check_stock` thành câu mơ hồ, xem model thật chọn tool kém đi thế nào.

## Lỗi hay gặp

| Lỗi | Cách sửa |
|---|---|
| `No module named 'mcp'` | Chạy lại Bước 1 |
| `ollama` không được nhận diện | Cài Ollama rồi mở terminal mới |
| `Failed to connect to Ollama` | Mở ứng dụng Ollama |
| `model ... not found` | `ollama pull <tên model>` |
| `address already in use` / `only one usage of each socket address` | Cổng 8000 đang bận: tắt bản `web.py` cũ bằng `Ctrl+C` |
| Chờ rất lâu không có chữ | Xem Ollama có đang tải model hay bận không: `ollama ps`. Quá `TIMEOUT` giây không có chữ nào thì agent tự báo lỗi |
| Trả lời sai, bịa sản phẩm | Model không gọi tool, xem mục "Chọn model nào?" |
| `Chưa có API key` | Thêm dòng `TAVILY_API_KEY=...` vào `.env` rồi lưu lại |
| `Tavily không tìm được: HTTP Error 401` | Key sai, chép lại từ trang của Tavily |
| `Tavily không tìm được: HTTP Error 429` hoặc `432` | Tìm quá nhanh hoặc đã hết lượt của gói |
| `No module named 'ddgs'` | `pip install ddgs` (chỉ cần cho tool tìm trên mạng) |
| `does not support tools` | Đổi sang model hỗ trợ tool |
