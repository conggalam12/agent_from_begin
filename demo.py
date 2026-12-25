"""Model giả và các kịch bản demo. Dùng khi chạy với --demo, không cần Ollama.

Chỉ có "model" là giả. Tool vẫn chạy thật và đọc/ghi db.json thật.
"""
import json
import time

THINK_SECONDS = 1  # giả vờ suy nghĩ mỗi vòng, đặt 0 để chạy nhanh


# ---------- 1. Cách trả lời của từng demo ----------
# results là danh sách kết quả tool, theo đúng thứ tự đã gọi.

def answer_buy_shirts(results):
    stock = results[1]["available"]
    total = results[2]["total"]
    return f"Áo sơ mi xanh size M còn {stock} chiếc. Mua 2 chiếc hết {total}đ."


def answer_product_list(results):
    lines = []
    for product in results[0]["products"]:
        lines.append(f"- {product['name']}: {product['price']}đ")
    return "Cửa hàng đang có:\n" + "\n".join(lines)


def answer_cheap_products(results):
    lines = []
    for product in results[0]["products"]:
        lines.append(f"- {product['name']}: {product['price']}đ")
    return "Các sản phẩm từ 200000đ trở xuống:\n" + "\n".join(lines)


def answer_jacket(results):
    if results[1]["available"] > 0:
        return f"Áo khoác gió đỏ size L còn {results[1]['available']} chiếc."

    other_sizes = []
    for size, count in results[1]["all_sizes"].items():
        if count > 0:
            other_sizes.append(f"{size} ({count} chiếc)")
    return "Áo khoác gió đỏ size L hết hàng. Size còn hàng: " + ", ".join(other_sizes) + "."


def answer_new_order(results):
    order = results[1]
    return (
        f"Đã đặt đơn số {order['id']} cho {order['customer']}: "
        f"{order['quantity']} {order['product']} size {order['size']}, tổng {order['total']}đ."
    )


def answer_old_order(results):
    order = results[0]
    return (
        f"Đơn số {order['id']} của {order['customer']}: "
        f"{order['quantity']} {order['product']} size {order['size']}, tổng {order['total']}đ."
    )


def answer_web(results):
    lines = []
    for row in results[0]["results"]:
        lines.append(f"- {row['title']}\n  {row['link']}")
    return "Tài liệu cửa hàng không có, mình tìm được trên mạng:\n" + "\n".join(lines)


# Với demo có "use_docs", phần tử cuối của results là đoạn tài liệu RAG tìm được.

def answer_from_docs(results):
    return f"Theo tài liệu của cửa hàng: {results[-1]}"


def answer_stock_and_docs(results):
    stock = results[1]["available"]
    return f"Áo polo xám size L còn {stock} chiếc.\nVề đổi trả: {results[-1]}"


# ---------- 2. Danh sách demo ----------
# steps: các tool model giả sẽ xin gọi, mỗi vòng lặp một tool.
# Muốn thêm demo: thêm một khối vào đây và một hàm answer_... ở trên.

DEMOS = [
    {
        "question": "Mua 2 áo sơ mi size M thì còn hàng không, hết bao nhiêu tiền?",
        "steps": [
            ("search_products", {"keyword": "áo sơ mi"}),
            ("check_stock", {"product_id": 2, "size": "M"}),
            ("calculate_total", {"product_id": 2, "quantity": 2}),
        ],
        "answer": answer_buy_shirts,
    },
    {
        "question": "Cửa hàng có những sản phẩm nào?",
        "steps": [("list_products", {})],
        "answer": answer_product_list,
    },
    {
        "question": "Có món nào dưới 200 nghìn không?",
        "steps": [("find_cheap_products", {"max_price": 200000})],
        "answer": answer_cheap_products,
    },
    {
        "question": "Áo khoác size L còn không?",
        "steps": [
            ("search_products", {"keyword": "áo khoác"}),
            ("check_stock", {"product_id": 4, "size": "L"}),
        ],
        "answer": answer_jacket,
    },
    {
        # Demo GHI database: mở db.json trước và sau khi chạy để so sánh
        "question": "Đặt cho Lan 1 áo thun trắng size M",
        "steps": [
            ("search_products", {"keyword": "áo thun"}),
            ("create_order", {"customer": "Lan", "product_id": 1, "size": "M", "quantity": 1}),
        ],
        "answer": answer_new_order,
    },
    {
        "question": "Đơn hàng số 1 gồm những gì?",
        "steps": [("get_order", {"order_id": 1})],
        "answer": answer_old_order,
    },
    {
        # Demo LỖI: kho không đủ nên tool từ chối, db.json không thay đổi
        "question": "Đặt cho Nam 100 quần jean size 32",
        "steps": [
            ("search_products", {"keyword": "quần jean"}),
            ("create_order", {"customer": "Nam", "product_id": 3, "size": "32", "quantity": 100}),
        ],
        "answer": answer_new_order,
    },
    {
        # Demo RAG: không cần tool, câu trả lời lấy từ docs/
        "question": "Đổi trả trong mấy ngày?",
        "steps": [],
        "use_docs": True,
        "answer": answer_from_docs,
    },
    {
        "question": "Phí ship ngoại tỉnh bao nhiêu?",
        "steps": [],
        "use_docs": True,
        "answer": answer_from_docs,
    },
    {
        # Demo RAG + TOOL: tồn kho lấy từ db.json, chính sách lấy từ docs/
        "question": "Áo polo size L còn không, và được đổi trả trong mấy ngày?",
        "steps": [
            ("search_products", {"keyword": "áo polo"}),
            ("check_stock", {"product_id": 5, "size": "L"}),
        ],
        "use_docs": True,
        "answer": answer_stock_and_docs,
    },
    {
        # Demo MẠNG: docs/ không có nên tìm trên internet. Cần có mạng và: pip install ddgs
        "question": "Xu hướng thời trang mùa đông năm nay là gì?",
        "steps": [("search_web", {"query": "xu hướng thời trang mùa đông năm nay"})],
        "answer": answer_web,
    },
    {
        # Demo TAVILY: cũng tìm trên mạng. Cần có mạng và TAVILY_API_KEY trong .env
        "question": "Màu sắc nào đang thịnh hành trong thời trang?",
        "steps": [("search_tavily", {"query": "màu sắc thịnh hành trong thời trang năm nay"})],
        "answer": answer_web,
    },
]


def get_questions():
    """Danh sách câu hỏi model giả trả lời được."""
    questions = []
    for demo in DEMOS:
        questions.append(demo["question"])
    return questions


# ---------- 3. Model giả ----------

def call_fake_model(messages, tools, live, model):
    """Giống call_ollama: nhận (messages, tools, live, model), trả về 1 tin nhắn."""
    time.sleep(THINK_SECONDS)

    # Lấy câu hỏi mới nhất, tài liệu RAG và kết quả các tool đã chạy cho câu hỏi đó
    question = ""
    context = ""
    results = []
    for message in messages:
        if message["role"] == "user":
            question = message["content"]
            context = ""
            results = []
        if message["role"] == "system":
            context = message["content"]
        if message["role"] == "tool":
            results.append(message["content"])

    # Tìm kịch bản của câu hỏi này
    demo = None
    for item in DEMOS:
        if item["question"].lower() == question.strip().lower():
            demo = item
    if demo is None:
        answer = "Mình là model giả, chỉ trả lời được các câu này:\n- " + "\n- ".join(get_questions())
        return {"role": "assistant", "content": answer}

    # Còn bước chưa làm -> xin gọi tool tiếp theo
    if len(results) < len(demo["steps"]):
        name, arguments = demo["steps"][len(results)]
        tool_call = {"function": {"name": name, "arguments": arguments}}
        return {"role": "assistant", "content": "", "tool_calls": [tool_call]}

    # Đã đủ thông tin -> trả lời
    data = []
    for text in results:
        data.append(json.loads(text))
    for result in data:
        if "error" in result:
            return {"role": "assistant", "content": f"Xin lỗi, không làm được: {result['error']}."}
    if demo.get("use_docs"):
        if not context:
            return {"role": "assistant", "content": "Xin lỗi, tài liệu của cửa hàng chưa có thông tin này."}
        # context gồm: câu mở đầu, đoạn 1, đoạn 2... (cách nhau 1 dòng trống). Lấy đoạn 1, bỏ tên file.
        best_passage = context.split("\n\n")[1]
        data.append(best_passage.split("] ", 1)[1])
    return {"role": "assistant", "content": demo["answer"](data)}
