import re


GENERIC_PITCH_PHRASES = {
    "sân nào",
    "các sân",
    "nhiều sân",
    "mọi sân",
    "xem sân",
    "có sân",
    "sân này",
}


def _normalize_text(text: str | None) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", text.strip())


def normalize_pitch_name(pitch_name: str | None) -> str | None:
    if not pitch_name:
        return None

    pitch_name = _normalize_text(pitch_name)
    pitch_name = pitch_name.strip(" ,.?;:!-")

    if not pitch_name:
        return None

    # Chuẩn hóa viết hoa đầu từ nhẹ nhàng
    return pitch_name


def _is_generic_pitch_phrase(text: str) -> bool:
    lowered = text.lower().strip()
    return lowered in GENERIC_PITCH_PHRASES


def has_pitch_like_pattern(text: str | None) -> bool:
    """
    Chỉ kiểm tra có dấu hiệu đang nhắc tới 1 sân cụ thể không.
    """
    if not text:
        return False

    lowered = text.lower()

    patterns = [
        r"\bsân\s+[^\s].+",
        r"\bpitch\s+[^\s].+",
    ]

    return any(re.search(pattern, lowered) for pattern in patterns)


def looks_like_pitch_query(text: str | None) -> bool:
    """
    Kiểm tra câu có vẻ đang hỏi trạng thái / thông tin 1 sân cụ thể.
    """
    if not text:
        return False

    lowered = text.lower()

    keywords = [
        "có trống không",
        "có rảnh không",
        "còn trống không",
        "còn rảnh không",
        "rảnh không",
        "trống không",
        "đặt được không",
        "book được không",
    ]

    has_pitch_word = "sân" in lowered or "pitch" in lowered
    has_query_keyword = any(keyword in lowered for keyword in keywords)

    return has_pitch_word and has_query_keyword


def extract_pitch_name_from_text(text: str | None) -> str | None:
    """
    Cố gắng extract tên sân từ câu user.

    Ví dụ:
    - 'sân Mỹ Đình ngày mai 19:30 đến 20:15 có trống không'
      -> 'Sân Mỹ Đình'
    - 'sân 11 Q1 - C ngày 2025-09-18 từ 07:30 đến 08:15 có rảnh không'
      -> 'Sân 11 Q1 - C'
    - 'cho tôi hỏi sân A1 có trống không'
      -> 'Sân A1'

    Không nên match các câu chung chung:
    - 'có sân nào không'
    - 'xem sân giúp tôi'
    - 'sân ở quận 1'
    """
    if not text:
        return None

    raw_text = _normalize_text(text)
    lowered = raw_text.lower()

    # Chặn các câu quá chung chung
    generic_patterns = [
        r"\bcó sân nào\b",
        r"\bsân nào\b",
        r"\bxem sân\b",
        r"\bcác sân\b",
        r"\bsân ở\b",
        r"\bsân tại\b",
        r"\bsân theo\b",
    ]
    if any(re.search(pattern, lowered) for pattern in generic_patterns):
        return None

    # Pattern 1: bắt từ "sân ..." cho tới trước các mốc ngày/giờ/từ khóa hỏi
    patterns = [
        r"\b(sân\s+.+?)(?=\s+(?:ngày\s+\d{1,2}[/\-]\d{1,2}[/\-]\d{4}|ngày\s+\d{4}[/\-]\d{1,2}[/\-]\d{1,2}|hôm nay|ngày mai|mai|ngày mốt|mốt|thứ\s+\d|thu\s+\d|từ\s+\d{1,2}|có trống không|có rảnh không|còn trống không|còn rảnh không|rảnh không|trống không|đặt được không|book được không|$))",
        r"\b(sân\s+.+?)(?=\s+(?:\d{4}[/\-]\d{1,2}[/\-]\d{1,2}|\d{1,2}[/\-]\d{1,2}[/\-]\d{4}|\d{1,2}:\d{2}|\d{1,2}h|$))",
    ]

    for pattern in patterns:
        match = re.search(pattern, raw_text, flags=re.IGNORECASE)
        if not match:
            continue

        pitch_name = match.group(1).strip()
        pitch_name = normalize_pitch_name(pitch_name)

        if not pitch_name:
            continue

        if _is_generic_pitch_phrase(pitch_name):
            continue

        return pitch_name

    # Fallback: nếu có "sân xxx" và sau đó là từ hỏi trực tiếp
    fallback = re.search(
        r"\b(sân\s+[^\?,\.!]+)",
        raw_text,
        flags=re.IGNORECASE,
    )
    if fallback:
        pitch_name = normalize_pitch_name(fallback.group(1))
        if pitch_name and not _is_generic_pitch_phrase(pitch_name):
            lowered_pitch = pitch_name.lower()
            if lowered_pitch not in {"sân", "sân nào", "sân ở", "sân tại"}:
                return pitch_name

    return None