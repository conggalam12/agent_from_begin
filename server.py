"""MCP server: chương trình cung cấp "tool" (công cụ) cho agent.

Bạn không cần tự chạy file này, agent.py sẽ tự chạy nó.
"""
from mcp.server import MCPServer

mcp = MCPServer("mini-shop")

# Dữ liệu giả của cửa hàng: mã sản phẩm -> thông tin
PRODUCTS = {
    1: {"name": "Áo thun trắng", "price": 150000, "stock": {"M": 5, "L": 0}},
    2: {"name": "Áo sơ mi xanh", "price": 320000, "stock": {"M": 2, "L": 4}},
    3: {"name": "Quần jean đen", "price": 450000, "stock": {"30": 3, "32": 1}},
}


# @mcp.tool() biến một hàm Python bình thường thành một tool.
# Model chỉ nhìn thấy: tên hàm, dòng mô tả """...""" và kiểu của tham số.
# Vì vậy hãy đặt tên và viết mô tả thật rõ.

@mcp.tool()
def search_products(keyword: str) -> list:
    """Tìm sản phẩm theo từ khóa trong tên. Trả về mã, tên và giá (VND)."""
    found = []
    for product_id, product in PRODUCTS.items():
        if keyword.lower() in product["name"].lower():
            found.append({"id": product_id, "name": product["name"], "price": product["price"]})
    return found


@mcp.tool()
def check_stock(product_id: int, size: str) -> dict:
    """Xem một sản phẩm còn bao nhiêu chiếc ở một size."""
    if product_id not in PRODUCTS:
        return {"error": "Không có sản phẩm này"}

    stock = PRODUCTS[product_id]["stock"]
    if size not in stock:
        return {"error": "Không có size này", "sizes": list(stock)}

    return {"available": stock[size]}


@mcp.tool()
def calculate_total(product_id: int, quantity: int) -> dict:
    """Tính tổng tiền (VND) khi mua một số lượng của một sản phẩm."""
    if product_id not in PRODUCTS or quantity < 1:
        return {"error": "Sản phẩm hoặc số lượng không hợp lệ"}

    return {"total": PRODUCTS[product_id]["price"] * quantity}


if __name__ == "__main__":
    # "stdio" = nói chuyện với agent qua bàn phím/màn hình ảo (stdin/stdout).
    # Vì vậy KHÔNG được print() trong file này.
    mcp.run(transport="stdio")
  