"""Prompt classification, rubric selection and configuration validation."""
import math
import re
import unicodedata
from .criteria_catalog import (
    TYPE_PROMPT, TYPE_TEMPLATE, TYPE_PROMPT_META, TYPE_TABLE, TYPE_STEM, TYPE_EMPTY, TYPE_IMAGE, TYPE_CREATIVE,
    TECH_ROLE_PLAY, TECH_FEW_SHOT, TECH_COT, TECH_FORMAT, TECH_CREATIVE,
    CRITERIA_CORE, CRITERIA_ROLE_PLAY, CRITERIA_FEW_SHOT, CRITERIA_COT, CRITERIA_FORMATTED_OUTPUT, CRITERIA_CREATIVE,
    REQUIRED_REWRITE_SECTIONS,
)
class ConfigurationError(Exception):
    pass

def validate_config(main_criteria: dict, tech_criteria: dict):
    if not isinstance(main_criteria, dict) or not main_criteria:
        raise ConfigurationError("Nhóm tiêu chí chính bị rỗng hoặc sai kiểu.")
    if not isinstance(tech_criteria, dict):
        raise ConfigurationError("Nhóm tiêu chí kỹ thuật phải là dict.")
    duplicate_ids = set(main_criteria) & set(tech_criteria)
    if duplicate_ids:
        raise ConfigurationError(
            f"Phát hiện ID tiêu chí bị trùng giữa Main và Tech: "
            f"{sorted(duplicate_ids)}"
        )
    all_criteria = {**main_criteria, **tech_criteria}
    for criterion_id, criterion in all_criteria.items():
        if not isinstance(criterion_id, str) or not criterion_id.strip():
            raise ConfigurationError("ID tiêu chí phải là chuỗi không rỗng.")
        if not isinstance(criterion, dict):
            raise ConfigurationError(
                f"Cấu hình tiêu chí '{criterion_id}' phải là dict."
            )
        name = criterion.get("name")
        rubric = criterion.get("rubric")
        weight = criterion.get("weight")
        if not isinstance(name, str) or not name.strip():
            raise ConfigurationError(
                f"Tiêu chí '{criterion_id}' thiếu tên hợp lệ."
            )
        if not isinstance(rubric, str) or not rubric.strip():
            raise ConfigurationError(
                f"Tiêu chí '{criterion_id}' thiếu rubric hợp lệ."
            )
        if isinstance(weight, bool) or type(weight) not in (int, float):
            raise ConfigurationError(
                f"Trọng số của '{criterion_id}' phải là số."
            )
        if not math.isfinite(weight) or weight <= 0:
            raise ConfigurationError(
                f"Trọng số của '{criterion_id}' phải hữu hạn và lớn hơn 0."
            )
    if len(REQUIRED_REWRITE_SECTIONS) != 11:
        raise ConfigurationError("Danh sách rewrite phải có đúng 11 mục.")
    if len(set(REQUIRED_REWRITE_SECTIONS)) != 11:
        raise ConfigurationError("Tên các mục rewrite không được trùng.")

# ==========================================
# LẤY TIÊU CHÍ THEO KỸ THUẬT
# Giữ nguyên hành vi chọn nhóm kỹ thuật theo classification.
# ==========================================
def get_criteria_by_type(classification: dict) -> dict:
    if not isinstance(classification, dict):
        raise ConfigurationError("classification phải là dict.")
    techniques = classification.get("techniques", [])
    if not isinstance(techniques, list):
        raise ConfigurationError("classification['techniques'] phải là list.")
    
    main_criteria = dict(CRITERIA_CORE)
    tech_criteria = {}
    
    if TECH_ROLE_PLAY in techniques:
        tech_criteria.update(CRITERIA_ROLE_PLAY)
    if TECH_FEW_SHOT in techniques:
        tech_criteria.update(CRITERIA_FEW_SHOT)
    if TECH_COT in techniques:
        tech_criteria.update(CRITERIA_COT)
    if TECH_FORMAT in techniques:
        tech_criteria.update(CRITERIA_FORMATTED_OUTPUT)
    if TECH_CREATIVE in techniques:
        tech_criteria.update(CRITERIA_CREATIVE)
        
    validate_config(main_criteria, tech_criteria)
    return {
        "main": main_criteria,
        "tech": tech_criteria,
    }

# ==========================================
# CHUẨN HÓA VÀ NHẬN DIỆN KEYWORD
# ==========================================
def normalize_for_matching(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = text.casefold()
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def match_keywords(text: str, keywords: list) -> bool:
    """
    So khớp cụm từ theo ranh giới từ.
    Tránh khớp một từ khóa nằm bên trong từ dài hơn.
    """
    if not isinstance(text, str) or not text.strip():
        return False
    normalized_text = normalize_for_matching(text)
    for keyword in keywords:
        normalized_keyword = normalize_for_matching(keyword)
        if not normalized_keyword:
            continue
        pattern = (
            r"(?<!\w)"
            + re.escape(normalized_keyword)
            + r"(?!\w)"
        )
        if re.search(pattern, normalized_text, flags=re.UNICODE):
            return True
    return False

def _starts_with_any(text: str, phrases: list) -> bool:
    """Kiểm tra cụm từ mở đầu, hữu ích cho ý định chính của prompt."""
    for phrase in phrases:
        normalized_phrase = normalize_for_matching(phrase)
        if text.startswith(normalized_phrase):
            return True
    return False

# ==========================================
# PHÂN LOẠI PROMPT
# Giữ nguyên schema trả về:
# {"main_task": ..., "techniques": [...]}
# ==========================================
def classify_prompt(prompt_text: str) -> dict:
    if not isinstance(prompt_text, str):
        return {"main_task": TYPE_EMPTY, "techniques": []}
        
    text = normalize_for_matching(prompt_text)
    if not text:
        return {"main_task": TYPE_EMPTY, "techniques": []}
        
    techniques = []
    
    # --------------------------------------
    # 1. Nhận diện kỹ thuật
    # Giảm khớp nhầm từ khóa quá rộng.
    # --------------------------------------
    role_phrases = [
        "đóng vai", "hãy vào vai", "giả sử bạn là", "bạn hãy đóng vai",
        "act as", "role:", "vai trò:",
    ]
    # "Bạn là" chỉ được xem là dấu hiệu vai trò khi đứng đầu
    # hoặc xuất hiện như một chỉ dẫn độc lập.
    role_detected = (
        match_keywords(text, role_phrases)
        or _starts_with_any(text, ["bạn là"])
    )
    if role_detected:
        techniques.append(TECH_ROLE_PLAY)
        
    few_shot_phrases = [
        "ví dụ 1:", "ví dụ mẫu:", "dưới đây là ví dụ",
        "few-shot", "input example:", "output example:",
    ]
    # Input:/Output: riêng lẻ có thể chỉ là nhãn văn bản,
    # vì vậy không tự động xem từng nhãn là few-shot.
    has_input_output_pair = (
        match_keywords(text, ["input:", "đầu vào:"])
        and match_keywords(text, ["output:", "đầu ra:"])
    )
    if match_keywords(text, few_shot_phrases) or has_input_output_pair:
        techniques.append(TECH_FEW_SHOT)
        
    cot_phrases = [
        "từng bước", "giải thích từng bước", "trình bày các bước giải",
        "suy luận từng bước", "chain of thought", "step-by-step", "cot",
    ]
    if match_keywords(text, cot_phrases):
        techniques.append(TECH_COT)
        
    format_phrases = [
        "json", "xml", "định dạng bảng", "markdown",
        "output format:", "yaml", "csv",
    ]
    if match_keywords(text, format_phrases):
        techniques.append(TECH_FORMAT)
        
    creative_phrases = [
        "viết truyện", "làm thơ", "sáng tác", "viết kịch bản",
        "viết quảng cáo", "viết content", "story", "poem", "script",
    ]
    if match_keywords(text, creative_phrases):
        techniques.append(TECH_CREATIVE)

    # --------------------------------------
    # 2. Nhận diện loại nhiệm vụ chính
    # Ưu tiên ý định chính thay vì chỉ dựa vào
    # sự xuất hiện của một từ khóa chuyên ngành.
    # --------------------------------------
    meta_phrases = [
        "viết prompt", "tạo prompt", "meta prompt", "prompt engineering",
        "cải thiện prompt", "tối ưu prompt", "đánh giá prompt", "chấm điểm prompt",
    ]
    creative_main_phrases = [
        "viết truyện", "làm thơ", "sáng tác", "viết bài văn", "viết kịch bản",
    ]
    image_phrases = [
        "vẽ ảnh", "tạo ảnh", "midjourney", "stable diffusion", "dall-e", "bức tranh",
    ]
    table_phrases = [
        "dạng bảng", "tạo bảng", "lập bảng", "excel", "markdown table",
    ]
    stem_phrases = [
        "toán", "vật lý", "hóa học", "phương trình", "tích phân", "thuật toán",
        "python", "javascript", "c++", "java", "lập trình", "viết code", "debug code",
    ]
    template_phrases = [
        "mẫu sau", "theo mẫu", "template", "điền vào chỗ trống",
    ]
    
    # Phân loại theo thứ tự ưu tiên.
    if match_keywords(text, meta_phrases):
        main_task = TYPE_PROMPT_META
    elif match_keywords(text, creative_main_phrases):
        main_task = TYPE_CREATIVE
    elif match_keywords(text, image_phrases):
        main_task = TYPE_IMAGE
    elif match_keywords(text, table_phrases):
        main_task = TYPE_TABLE
    # Template được ưu tiên trước STEM để tránh phân loại
    # nhầm yêu cầu "điền vào mẫu phương trình" thành STEM
    # chỉ vì có từ chuyên ngành.
    elif match_keywords(text, template_phrases):
        main_task = TYPE_TEMPLATE
    elif match_keywords(text, stem_phrases):
        main_task = TYPE_STEM
    else:
        main_task = TYPE_PROMPT

    # Loại bỏ kỹ thuật trùng lặp, giữ nguyên thứ tự.
    techniques = list(dict.fromkeys(techniques))
    
    return {
        "main_task": main_task,
        "techniques": techniques,
    }
