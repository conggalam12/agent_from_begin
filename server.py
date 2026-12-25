"""MCP server: chương trình cung cấp "tool" (công cụ) cho agent.

Bạn không cần tự chạy file này, agent.py sẽ tự chạy nó.
"""
import json
from pathlib import Path

from mcp.server import MCPServer

mcp = MCPServer("mini-shop")

DB_FILE = Path(__file__).with_name("db.json")


# ---------- 1. Đọc và ghi database ----------
# db.json có 2 "bảng": products (sản phẩm) và orders (đơn hàng).

def load_db():
    """Đọc db.json thành dict. Mỗi lần gọi tool đều đọc lại nên luôn có dữ liệu mới nhất."""
    return json.loads(DB_FILE.read_text(encoding="utf-8"))


def save_db(db):
    """Ghi dict xuống db.json."""
    DB_FILE.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")


def find_by_id(rows, row_id):
    """Tìm một dòng theo id, không có thì trả về None."""
    for row in rows:
        if row["id"] == row_id:
            return row
    return None


# ---------- 2. Các tool chỉ ĐỌC database ----------
# @mcp.tool() biến một hàm Python bình thường thành một tool.
# Model chỉ nhìn thấy: tên hàm, dòng mô tả """...""" và kiểu của tham số.
# Vì vậy hãy đặt tên và viết mô tả thật rõ.

@mcp.tool()
def list_products() -> dict:
    """Liệt kê tất cả sản phẩm của cửa hàng: mã, tên, giá (VND) và tồn kho từng size."""
    return {"products": load_db()["products"]}


@mcp.tool()
def search_products(keyword: str) -> dict:
    """Tìm sản phẩm theo từ khóa trong tên. Trả về mã, tên và giá (VND)."""
    found = []
    for product in load_db()["products"]:
        if keyword.lower() in product["name"].lower():
            found.append({"id": product["id"], "name": product["name"], "price": product["price"]})
    return {"products": found}


@mcp.tool()
def find_cheap_products(max_price: int) -> dict:
    """Tìm các sản phẩm có giá không quá max_price (VND)."""
    found = []
    for product in load_db()["products"]:
        if product["price"] <= max_price:
            found.append({"id": product["id"], "name": product["name"], "price": product["price"]})
    return {"products": found}


@mcp.tool()
def check_stock(product_id: int, size: str) -> dict:
    """Xem một sản phẩm còn bao nhiêu chiếc ở một size, và tồn kho của tất cả các size."""
    product = find_by_id(load_db()["products"], product_id)
    if product is None:
        return {"error": "Không có sản phẩm này"}

    stock = product["stock"]
    size = size.upper()
    if size not in stock:
        return {"error": f"Không có size {size}", "all_sizes": stock}

    return {"available": stock[size], "all_sizes": stock}


@mcp.tool()
def calculate_total(product_id: int, quantity: int) -> dict:
    """Tính tổng tiền (VND) khi mua một số lượng của một sản phẩm. Chỉ tính, không đặt hàng."""
    product = find_by_id(load_db()["products"], product_id)
    if product is None or quantity < 1:
        return {"error": "Sản phẩm hoặc số lượng không hợp lệ"}

    return {"total": product["price"] * quantity}


@mcp.tool()
def get_order(order_id: int) -> dict:
    """Xem thông tin một đơn hàng theo mã đơn."""
    order = find_by_id(load_db()["orders"], order_id)
    if order is None:
        return {"error": f"Không có đơn hàng số {order_id}"}
    return order


# ---------- 3. Tool tìm trên MẠNG ----------

@mcp.tool()
def search_web(query: str) -> dict:
    """Tìm trên mạng kiến thức chung như xu hướng, thời tiết, cách phối đồ. Chỉ dùng khi tài liệu của cửa hàng không có. Không dùng để tìm giá, tồn kho hay chính sách của cửa hàng."""
    try:
        from ddgs import DDGS  # import ở đây để chưa cài ddgs thì các tool khác vẫn chạy

        rows = DDGS(timeout=10).text(query, max_results=3)
    except Exception as error:  # ví dụ: chưa cài ddgs, mất mạng, bị chặn
        return {"error": f"Không tìm được trên mạng: {error}"}

    found = []
    for row in rows:
        found.append({"title": row["title"], "text": row["body"], "link": row["href"]})
    return {"results": found}


# ---------- 4. Tool GHI vào database ----------

@mcp.tool()
def create_order(customer: str, product_id: int, size: str, quantity: int) -> dict:
    """Đặt hàng: tạo đơn mới và trừ tồn kho. Chỉ dùng khi khách đã nói rõ là muốn đặt mua."""
    db = load_db()
    product = find_by_id(db["products"], product_id)
    size = size.upper()

    # Kiểm tra trước khi ghi: không bao giờ tin hoàn toàn vào tham số model đưa
    if product is None or quantity < 1:
        return {"error": "Sản phẩm hoặc số lượng không hợp lệ"}
    if size not in product["stock"]:
        return {"error": f"Không có size {size}"}
    if quantity > product["stock"][size]:
        return {"error": f"Không đủ hàng, {product['name']} size {size} chỉ còn {product['stock'][size]} chiếc"}

    last_id = 0
    for order in db["orders"]:
        last_id = max(last_id, order["id"])

    new_order = {
        "id": last_id + 1,
        "customer": customer,
        "product_id": product_id,
        "product": product["name"],
        "size": size,
        "quantity": quantity,
        "total": product["price"] * quantity,
    }
    product["stock"][size] -= quantity
    db["orders"].append(new_order)
    save_db(db)
    return new_order


if __name__ == "__main__":
    # "stdio" = nói chuyện với agent qua bàn phím/màn hình ảo (stdin/stdout).
    # Vì vậy KHÔNG được print() trong file này.
    mcp.run(transport="stdio")
