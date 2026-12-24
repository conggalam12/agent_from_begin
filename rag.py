"""RAG đơn giản: tìm đoạn tài liệu liên quan rồi đưa cho model đọc trước khi trả lời.

    python rag.py "đổi trả trong mấy ngày?"   # chạy thử riêng phần tìm kiếm

RAG gồm 3 bước:
    1. CẮT   : cắt tài liệu trong thư mục docs/ thành nhiều đoạn nhỏ
    2. TÌM   : chấm điểm từng đoạn, lấy vài đoạn liên quan nhất với câu hỏi
    3. GHÉP  : ghép các đoạn đó thành một tin nhắn cho model đọc
"""
import math
import re
import sys
from pathlib import Path

DOCS_FOLDER = Path(__file__).with_name("docs")
TOP_K = 2  # lấy tối đa mấy đoạn

# False: tìm theo TỪ giống nhau, không cần cài gì thêm.
# True : tìm theo Ý NGHĨA bằng model embedding, cần chạy trước: ollama pull bge-m3
USE_EMBEDDING = False
EMBED_MODEL = "bge-m3"

# Đoạn dưới điểm này coi như không liên quan. Hai cách tìm có thang điểm khác nhau.
MIN_WORD_SCORE = 0.35
MIN_EMBEDDING_SCORE = 0.5

# Những từ xuất hiện khắp nơi, không giúp tìm kiếm
STOP_WORDS = {
    "và", "là", "có", "không", "thì", "bao", "nhiêu", "được", "cho", "của", "mấy", "những",
    "nào", "gì", "hết", "còn", "trong", "với", "tôi", "mình", "shop", "cửa", "hàng", "như", "thế",
    "áo", "quần", "size", "sản", "phẩm",  # câu hỏi mua hàng nào cũng có
}


# ---------- Bước 1: CẮT ----------

def load_chunks():
    """Đọc mọi file .md trong docs/, mỗi đoạn văn (cách nhau 1 dòng trống) là một chunk."""
    chunks = []
    for file in sorted(DOCS_FOLDER.glob("*.md")):
        paragraphs = file.read_text(encoding="utf-8").strip().split("\n\n")
        title = paragraphs[0].replace("#", "").strip()  # đoạn đầu là tiêu đề
        for paragraph in paragraphs[1:]:
            # Gắn tiêu đề vào từng đoạn, để đứng một mình vẫn hiểu nó nói về gì
            chunks.append({"source": file.name, "text": f"{title}: {paragraph.strip()}"})
    return chunks


# ---------- Bước 2: TÌM ----------

def get_words(text):
    """Tách câu thành tập hợp các từ, bỏ từ chỉ có 1 chữ cái và các từ quá phổ biến."""
    return set(re.findall(r"\w\w+", text.lower())) - STOP_WORDS


def score_by_words(question, chunks):
    """Điểm = phần từ trong câu hỏi có mặt trong đoạn. Từ càng hiếm càng đáng giá."""
    question_words = get_words(question)
    chunk_words = []
    for chunk in chunks:
        chunk_words.append(get_words(chunk["text"]))

    # Trọng số của mỗi từ: có mặt ở càng ít đoạn thì càng lớn
    weights = {}
    for word in question_words:
        count = 0
        for words in chunk_words:
            if word in words:
                count += 1
        weights[word] = math.log((len(chunks) + 1) / (count + 1)) + 0.1

    total = sum(weights.values()) or 1
    scores = []
    for words in chunk_words:
        matched = 0
        for word in question_words & words:
            matched += weights[word]
        scores.append(matched / total)
    return scores


def score_by_embedding(question, chunks):
    """Điểm = độ giống nhau về ý nghĩa, tính bằng model embedding của Ollama."""
    import ollama

    # Embedding biến mỗi câu thành một dãy số. Câu gần nghĩa thì dãy số gần giống nhau.
    texts = [question]
    for chunk in chunks:
        texts.append(chunk["text"])
    vectors = ollama.embed(model=EMBED_MODEL, input=texts).embeddings

    scores = []
    for vector in vectors[1:]:
        scores.append(cosine(vectors[0], vector))
    return scores


def cosine(a, b):
    """Độ giống nhau của 2 dãy số: 1 là cùng hướng, 0 là không liên quan."""
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.hypot(*a) * math.hypot(*b))


def search(question):
    """Trả về các đoạn liên quan nhất, điểm cao đứng trước."""
    chunks = load_chunks()
    if not chunks:
        return []
    if USE_EMBEDDING:
        scores, min_score = score_by_embedding(question, chunks), MIN_EMBEDDING_SCORE
    else:
        scores, min_score = score_by_words(question, chunks), MIN_WORD_SCORE

    found = []
    for chunk, score in zip(chunks, scores):
        if score >= min_score:
            found.append({"source": chunk["source"], "text": chunk["text"], "score": round(score, 2)})
    found.sort(key=lambda chunk: chunk["score"], reverse=True)
    return found[:TOP_K]


# ---------- Bước 3: GHÉP ----------

def build_context(question):
    """Tạo nội dung đưa cho model đọc. Không có đoạn nào liên quan thì trả về chuỗi rỗng."""
    found = search(question)
    if not found:
        return ""

    parts = ["Tài liệu của cửa hàng có thể liên quan đến câu hỏi trên:"]
    for chunk in found:
        print(f"  [RAG] tìm thấy: {chunk['source']} (điểm {chunk['score']})")
        parts.append(f"[{chunk['source']}] {chunk['text']}")
    return "\n\n".join(parts)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    question = " ".join(sys.argv[1:]) or "đổi trả trong mấy ngày?"
    print("Câu hỏi:", question)
    print(build_context(question) or "Không có đoạn nào liên quan.")
