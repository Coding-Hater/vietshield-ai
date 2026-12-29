import re
import unicodedata

REDACTIONS = (
    ("[EMAIL]", re.compile(r"(?<!\w)[\w.+%-]+@[\w-]+(?:\.[\w-]+)+", re.IGNORECASE)),
    ("[URL]", re.compile(
        r"\b(?:https?://|www\.|hxxps?://)[^\s<>]+"
        r"|(?<![\w.])(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![\w.])"
        r"|(?<![\w@])(?:[\w-]+\.)+(?:[^\W\d_]{2,}|xn--[\w-]+)(?::\d+)?(?:[/?#][^\s<>]*)?",
        re.IGNORECASE,
    )),
    ("[MA_XAC_THUC]", re.compile(
        r"(\b(?:otp|mã xác thực|mã xác minh)\s*[:=-]?\s*)[A-Z0-9]{4,10}\b",
        re.IGNORECASE,
    )),
    ("[SO_DIEN_THOAI]", re.compile(
        r"(?<![\w\d])(?:\+?84|0)(?:[ .-]?\d){9,10}(?![\w\d])"
    )),
    ("[DAY_SO]", re.compile(r"(?<!\d)\d(?:[ .-]?\d){7,}(?!\d)")),
    ("[TAI_KHOAN]", re.compile(r"(?<!\w)@[\w.-]+")),
)

MANUAL_PLACEHOLDERS = (
    "[TEN]", "[DIA_CHI]", "[TAI_KHOAN]", "[MA_GIAO_DICH]",
    "[MA_XAC_THUC]", "[EMAIL]", "[URL]", "[SO_DIEN_THOAI]", "[DAY_SO]",
)


def normalized_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = "".join(
        char for char in text
        if char.isspace() or unicodedata.category(char) not in {"Cc", "Cf"}
    )
    return " ".join(text.split())


def duplicate_key(text: str) -> str:
    return unicodedata.normalize("NFKC", normalized_text(text)).casefold()


# Chỉ gỡ che ở ranh giới câu rõ ràng. Giữ URL có scheme, đường dẫn,
# tên nhiều tầng, mã IDNA và phần mở rộng không nằm trong tập từ này.
SENTENCE_JOIN = re.compile(
    r"[^\W\d_]+\.(?:Anh|Chị|Em|Mình|Tôi|Bạn|Chúng|Cảm|Hãy|Nếu|Để|Quý|Vậy|Vì|Nhưng|Đây)"
)


def _replace_url(match: re.Match) -> str:
    token = match[0]
    before = match.string[:match.start()]
    after = match.string[match.end():]
    if (SENTENCE_JOIN.fullmatch(token)
            and (not before or before[-1].isspace())
            and re.match(r"\s+[^\W\d_]", after)
            and not token.lower().startswith("www.")):
        return token
    return "[URL]"


def redact(text: str, *, legacy: bool = False) -> str:
    text = normalized_text(text)
    for replacement, pattern in REDACTIONS:
        if replacement == "[URL]" and not legacy:
            text = pattern.sub(_replace_url, text)
        elif replacement == "[MA_XAC_THUC]":
            text = pattern.sub(lambda match: match[1] + replacement, text)
        else:
            text = pattern.sub(replacement, text)
    # Treat spreadsheet formula prefixes as literal text.
    if text.startswith(("=", "+", "-", "@")):
        text = "'" + text
    return text


def has_text_signal(text: str) -> bool:
    for placeholder in MANUAL_PLACEHOLDERS:
        text = text.replace(placeholder, " ")
    return any(char.isalpha() for char in text)


PLACEHOLDERS = re.compile(r"\[[A-Z][A-Z_]{1,23}\]", re.IGNORECASE)
NUMERIC_TOKEN = re.compile(r"(?u)\w*\d\w*")
LINK_DOT = re.compile(r"(?<=\w)\s*(?:\[\s*\.\s*\]|\(\s*\.\s*\))\s*(?=\w)")
LINK_SCHEME = re.compile(r"\b(h(?:tt|xx)ps?)\s*:\s*/\s*/\s*", re.IGNORECASE)
IDENTITY_FIELD = re.compile(
    r"\b(họ và tên|họ tên|tên khách hàng|chủ tài khoản|người nhận|người gửi|"
    r"người thụ hưởng|địa chỉ|ho va ten|ho ten|ten khach hang|chu tai khoan|"
    r"nguoi nhan|nguoi gui|nguoi thu huong|dia chi)"
    r"\s*[:=]\s*((?:\[[^\]]+\])|[^,.;\n\[\]]{1,100})",
    re.IGNORECASE,
)
PERSON_NAME = re.compile(
    r"(?<!\w)(?:Nguyễn|Trần|Phạm|Hoàng|Huỳnh|Phan|Vũ|Võ|Đặng|Bùi|Đỗ|Hồ|"
    r"Nguyen|Tran|Pham|Hoang|Huynh|Phan|Dang|Bui)"
    r"(?:[ \t]+(?-i:[A-ZÀ-ỸĐ][^\W\d_]+)){1,4}(?!\w)"
)
SECRET_CODE = re.compile(
    r"(\b(?:mã otp|ma otp|otp|mã xác thực|ma xac thuc|mã xác minh|ma xac minh|"
    r"mã giao dịch|ma giao dich|mã đơn hàng|ma don hang|mã vận đơn|ma van don)"
    r"\s*(?:(?:là|la|code|gd)\s+)*[:=]?\s*)"
    r"([A-Z0-9-]{4,24})(?![\w-])",
    re.IGNORECASE,
)
RESIDUAL = re.compile(r"\d|[^\s<>]+@[^\s<>]+|(?:https?|hxxps?)\s*[:：]\s*[/／]", re.IGNORECASE)


# Chỉ ngoại lệ tên đường công cộng trong ngữ cảnh rõ. Vẫn che địa chỉ
# có số nhà, trường định danh và tên người không đi kèm từ chỉ đường.
STREET_CONTEXT = re.compile(r"(?:^|[^\w])(?:đường|phố)\s+$", re.IGNORECASE)
PUBLIC_STREETS = {"Trần Hưng Đạo", "Nguyễn Huệ", "Trần Phú", "Nguyễn Trãi", "Phan Đình Phùng"}


def _replace_person(match: re.Match) -> str:
    prefix = match.string[:match.start()]
    street = STREET_CONTEXT.search(prefix)
    if street and match[0] in PUBLIC_STREETS:
        lead = prefix[:street.start()].rstrip()
        if not re.search(r"\d|\[(?:NUM|DAY_SO)\]|địa chỉ|dia chi|số nhà", lead, re.IGNORECASE):
            return match[0]
    return "[PERSONAL]"


def mask_public_text(text: str, *, legacy: bool = False) -> str:
    text = unicodedata.normalize("NFKC", text)
    defanged = bool(LINK_DOT.search(text))
    text = LINK_DOT.sub(".", text)
    text = LINK_SCHEME.sub(r"\1://", text)
    text = IDENTITY_FIELD.sub(r"\1: [PERSONAL]", text)
    text = PERSON_NAME.sub("[PERSONAL]" if legacy else _replace_person, text)
    text = SECRET_CODE.sub(
        lambda match: match[1] + "[CODE]" if any(c.isdigit() for c in match[2]) else match[0],
        text,
    )
    text = redact(text, legacy=legacy or defanged)
    return NUMERIC_TOKEN.sub("[NUM]", text)


def significant_text(text: str) -> str:
    return " ".join(re.findall(r"[^\W\d_]+", PLACEHOLDERS.sub(" ", text)))
