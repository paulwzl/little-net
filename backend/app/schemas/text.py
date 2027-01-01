import unicodedata

# 控制字元、零寬與文字方向字元、分行與分段符號
INVISIBLE_CATEGORIES = {"Cc", "Cf", "Zl", "Zp"}


def reject_null_character(value: str) -> str:
    # PostgreSQL 的文字欄位不能存放這個字元
    if "\x00" in value:
        raise ValueError("不可包含空字元")
    return value


def reject_invisible_characters(value: str) -> str:
    if any(unicodedata.category(character) in INVISIBLE_CATEGORIES for character in value):
        raise ValueError("不可包含看不見的字元")
    return value
