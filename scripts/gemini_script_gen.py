#!/usr/bin/env python3
"""
Generate 5 pairs (10 lines) of TikTok 15s Vietnamese scripts directly from product images
using the external Gemini API (google-genai) so Antigravity spends ZERO vision/writing tokens.
Supports V2-OK (production stable default) and V3-Win (experimental), enforces strict QA,
and can launch the 1-page Review Studio (--review) directly for human sign-off.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import excel_v2ok_writer as qa_mod  # noqa: E402
import smart_crop_and_review as crop_mod  # noqa: E402

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")
DEFAULT_ENV_CANDIDATES = (
    SCRIPT_DIR.parent / ".env",
    Path(r"D:\OneDrive\kenh tiktok\AI_Storyboard_Studio\.env"),
)

MODEL_FALLBACKS = (
    "gemini-3-flash-preview",
    "gemini-flash-latest",
    "gemini-3.1-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-3.5-flash-lite",
)

CLICHE_PHRASES = (
    "cơ hội sở hữu",
    "chân ái",
    "làm mưa làm gió",
    "người bạn đồng hành lý tưởng",
    "mang cả thế giới",
    "tuyệt phẩm",
    "đỉnh cao",
)


def resolve_gemini_api_key(cli_key: str) -> str:
    """Resolve GEMINI_API_KEY from CLI flag, environment, or local .env files without printing it."""
    if cli_key.strip():
        return cli_key.strip()
    if os.environ.get("GEMINI_API_KEY", "").strip():
        return os.environ["GEMINI_API_KEY"].strip()
    for env_path in DEFAULT_ENV_CANDIDATES:
        if env_path.is_file():
            for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if line.startswith("GEMINI_API_KEY=") and not line.startswith("#"):
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if val:
                        return val
    raise SystemExit(
        "Khong tim thay GEMINI_API_KEY. Hay dat bien moi truong GEMINI_API_KEY hoac tao file .env."
    )


def collect_images(images_arg: list[str], image_dir_arg: str, mode: str = "V2-OK") -> list[Path]:
    """Collect clean product/storyboard images from explicit paths or a folder."""
    selected: list[Path] = []
    for item in images_arg:
        p = Path(item).resolve()
        if p.is_file():
            selected.append(p)
    if not selected and image_dir_arg:
        d = Path(image_dir_arg).resolve()
        if not d.is_dir():
            raise SystemExit(f"Khong tim thay thu muc anh: {d}")
        all_imgs = sorted([p for p in d.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
        if mode == "Storyboard-Auto":
            solos = [p for p in all_imgs if crop_mod.classify_role(p.name) == "solo"]
            acts = [p for p in all_imgs if crop_mod.classify_role(p.name) == "act"]
            mods = [p for p in all_imgs if crop_mod.classify_role(p.name) == "model"]
            selected = solos[:2] + acts[:4] + mods[:5]
            if not selected:
                selected = all_imgs[:11]
        else:
            fixed = [d / f"{i}.png" for i in (1, 2, 3) if (d / f"{i}.png").is_file()]
            selected = fixed if fixed else all_imgs[:3]
    if not selected:
        raise SystemExit("Can it nhat 1 anh san pham (--images hoac --image-dir).")
    return selected[:11] if mode == "Storyboard-Auto" else selected[:3]


def build_prompt(
    channel: str,
    mode: str,
    folder_num: str,
    product_hint: str,
    price_hint: str,
    extra_notes: str,
    image_names: list[str] | None = None,
) -> str:
    """Build strict Gemini prompt with consistent channel persona, varied price anchors, and zero cliches."""
    if channel == "tui_xach":
        persona = "Túi xách / Thời trang"
        pronoun_rule = (
            "- XƯNG HÔ NHẤT QUÁN 100%: Luôn xưng 'em', gọi người xem là 'các bác' hoặc 'các chị em mình' XUYÊN SUỐT CẢ 10 ĐOẠN (tuyệt đối KHÔNG trộn lẫn sang 'anh chị' ở bất kỳ câu nào, kể cả câu chốt đơn cuối!)."
        )
        cta_line = "Các bác bấm ngay nút mua màu đỏ bên dưới để chốt đơn trước khi hết ưu đãi nhé."
        price_anchor_tpl = "Giá không phải [MỐC A], [MỐC B] cũng không, mỗi tài khoản các bác thấy một mức giá khác nhau nhé."
    else:
        persona = "Gia dụng đời sống"
        pronoun_rule = (
            "- XƯNG HÔ NHẤT QUÁN 100%: Luôn xưng 'em', gọi người xem là 'anh chị' XUYÊN SUỐT CẢ 10 ĐOẠN (kể cả câu mở đầu lẫn câu chốt đơn cuối)."
        )
        cta_line = "Anh chị bấm ngay nút mua màu đỏ bên dưới để chốt đơn trước khi hết ưu đãi nhé."
        price_anchor_tpl = "Giá không phải [MỐC A], [MỐC B] cũng không, mỗi tài khoản anh chị thấy một mức giá khác nhau nhé."

    if mode == "Storyboard-Auto":
        names = image_names or []
        solo_names = [n for n in names if crop_mod.classify_role(n) == "solo"]
        act_names = [n for n in names if crop_mod.classify_role(n) == "act"]
        mod_names = [n for n in names if crop_mod.classify_role(n) == "model"]
        schema_extra = ',\n  "clip_images": [["SOLO_01.png", "SOLO_02.png", "ACT_01.png", "MOD_01.png"]]'
        structure_rules = f"""
CHUẨN KỊCH BẢN STORYBOARD-AUTO (Kiểm soát 100% tình tiết theo 4 ảnh từng clip):
Kho ảnh bạn vừa xem được phân 3 nhóm (PHẢI dùng ĐÚNG TÊN FILE thật bên dưới):
- Nhóm SOLO (ảnh gốc SP): {solo_names}
- Nhóm ACT (tình tiết công năng thực tế): {act_names}
- Nhóm MOD (người mẫu Last Frame chốt cảnh): {mod_names}

NHIỆM VỤ GHÉP ẢNH + ĐẠO DIỄN + LỜI THOẠI CHO ĐỦ 10 CLIP (1-1, 1-2, 2-1, 2-2, 3-1, 3-2, 4-1, 4-2, 5-1, 5-2):
1. Mảng `clip_images` (ĐÚNG 10 phần tử): mỗi phần tử là đúng 4 tên file `[Ảnh_1_SOLO, Ảnh_2_SOLO, Ảnh_3_ACT, Ảnh_4_MOD]`.
   - Ảnh 1 & Ảnh 2 lấy từ Nhóm SOLO (nếu nhóm SOLO chỉ có 1 ảnh thì lặp lại ảnh đó).
   - Ảnh 3 lấy từ Nhóm ACT (xoay vòng đều hết các ảnh ACT giữa 5 cặp để mỗi cặp thể hiện 1 tình tiết công năng KHÁC NHAU; nếu nhóm ACT rỗng mới lấy từ MOD).
   - Ảnh 4 (Last Frame) lấy từ Nhóm MOD (xoay vòng tự nhiên).
2. Mảng `scene_prompts` (ĐÚNG 10 phần tử): MỖI phần tử BẮT BUỘC giữ nguyên định dạng 3 bước ghi rõ mốc giây và số ảnh bên dưới:
   "- Bước 1 (Giây 0-4, dùng Ảnh 1-2): <cận chi tiết sản phẩm trong Ảnh 1-2: phom dáng, chất liệu, logo>. - Bước 2 (Giây 4-10, dùng Ảnh 3): Match-Cut dứt khoát sang ĐÚNG hành động đang thấy trong Ảnh 3 (`ACT`), mô tả rõ tay/vật tương tác gì. - Bước 3 (Giây 10-15, dùng Ảnh 4 Last Frame): Cắt mượt về người mẫu trong Ảnh 4 (`MOD`), biểu cảm tự nhiên đọc trọn câu cuối."
3. Mảng `lines` (ĐÚNG 10 câu thoại):
   - Lời thoại của clip `i` PHẢI khớp 100% với hành động bạn nhìn thấy ở Ảnh 3 (`clip_images[i][2]`) và bối cảnh/biểu cảm ở Ảnh 4 (`clip_images[i][3]`). Tuyệt đối không viết cảnh không có trong ảnh!
   - Phần 1 (1-1, 2-1, 3-1, 4-1, 5-1): 5 hook KHÁC NHAU hoàn toàn giữa 5 cặp + công năng thấy trong Ảnh 3 + neo giá "{price_anchor_tpl}".
   - Phần 2 (1-2, 2-2, 3-2, 4-2, 5-2): Chi tiết/kết quả thấy trong Ảnh 3 & Ảnh 4 + uy tín ĐÚNG SỐ THẬT trên ảnh + CTA kết: "{cta_line}"."""
    elif mode == "V3-Win":
        schema_extra = ""
        structure_rules = f"""
CHUẨN KỊCH BẢN V3-Win (5 cặp = 10 đoạn thoại):
- Phần 1 (1-1, 2-1, 3-1, 4-1, 5-1):
  + Giây 0-4: Dùng 5 hook KHÁC NHAU hoàn toàn giữa 5 cặp (1: Lợi ích/Combo, 2: Tổng kho xả giá, 3: So sánh mua ngoài tiệm, 4: Nỗi đau đồ cũ chật/bất tiện, 5: Kết quả bất ngờ). KHÔNG dùng câu sáo rỗng "Khoan lướt vội, shop mới mở".
  + Giây 4-10 (GIỮA phần 1): Đưa neo giá lên sớm: "{price_anchor_tpl}".
  + Giây 10-15: Chốt chất liệu/thông số thật nổi bật dẫn sang phần 2.
- Phần 2 (1-2, 2-2, 3-2, 4-2, 5-2):
  + Mô tả cận chi tiết + tình huống sử dụng thực tế cụ thể + điểm tựa uy tín ĐÚNG SỐ THẬT trên ảnh (ví dụ: bốn phẩy bảy sao, hơn ba nghìn tám trăm lượt bán, miễn phí vận chuyển) + CTA kết: "{cta_line}"
- Đồng thời sinh `scene_prompts` gồm 10 mô tả cảnh quay ngắn gọn (18-28 từ) biến hóa cho 10 clip."""
    else:
        structure_rules = f"""
CHUẨN KỊCH BẢN V2-OK (5 cặp = 10 đoạn thoại):
- Phần 1 (1-1, 2-1, 3-1, 4-1, 5-1):
  + Hook mở đầu tự nhiên như người thật đang trò chuyện (5 hook KHÁC NHAU hoàn toàn: 1. vấn đề gặp phải, 2. đổi thói quen cũ bất tiện, 3. hôm nay sàn trợ giá, 4. so sánh mua ở ngoài, 5. giới hạn ưu đãi trong ngày).
  + Tên sản phẩm + 3 đến 4 thông số/công năng thật nhìn thấy trong ảnh.
  + Kết bằng công thức neo giá: "{price_anchor_tpl}"
- Phần 2 (1-2, 2-2, 3-2, 4-2, 5-2):
  + Thiết kế, chất liệu, tình huống dùng thật trong đời sống (mỗi cặp nhấn một góc khác nhau) + số sao/lượt bán/freeship ĐÚNG THẬT như trên ảnh (không tự làm tròn sai lệch) + CTA kết: "{cta_line}"
- Mảng `scene_prompts` để rỗng `[]`."""
        schema_extra = ""

    return f"""Bạn là người bán hàng livestream TikTok Shop thực thụ, nói chuyện tự nhiên, mộc mạc, gần gũi (giọng văn nói 15 giây/clip).
Quan sát kỹ các hình ảnh sản phẩm đính kèm để lấy ĐÚNG 100% thông tin thật (tên sản phẩm, chất liệu, kích thước, màu sắc, giá bán hiển thị nếu có, số sao đánh giá chính xác, số lượt bán chính xác). Tuyệt đối KHÔNG bịa tính năng, KHÔNG bịa số sao/lượt bán nếu ảnh và Ghi chú thêm không có (nếu không thấy số sao/lượt bán thật thì chuyển sang nhấn chính sách kiểm hàng/đổi trả hoặc độ bền chất liệu), và KHÔNG làm tròn sai số sao/lượt bán thật.

Ngành hàng: {persona}
{pronoun_rule}
- ĐA DẠNG 5 CẶP MỐC GIÁ BẮT BUỘC: 5 phần 1 (1-1, 2-1, 3-1, 4-1, 5-1) PHẢI DÙNG 5 CẶP MỐC GIÁ [MỐC A, MỐC B] KHÁC NHAU HOÀN TOÀN. Cả MỐC A và MỐC B đều phải CAO HƠN giá bán thật khoảng 30% đến 150% và giảm dần (ví dụ nếu giá thật khoảng chín mươi nghìn: cặp 1 dùng 'hai trăm nghìn, một trăm rưỡi'; cặp 2 dùng 'hai trăm rưỡi, một trăm tám mươi nghìn'; cặp 3 dùng 'một trăm chín mươi nghìn, một trăm bốn mươi nghìn'; cặp 4 dùng 'ba trăm nghìn, hai trăm nghìn'; cặp 5 dùng 'một trăm bảy mươi nghìn, một trăm ba mươi nghìn'). KHÔNG nói ra giá bán thật.

Thông tin bổ sung từ người dùng:
- Folder số: {folder_num}
- Tên SP gợi ý: {product_hint or "(tự nhận diện chính xác từ ảnh)"}
- Giá bán tham khảo: {price_hint or "(lấy từ ảnh nếu có)"}
- Ghi chú thêm: {extra_notes or "Không có"}

{structure_rules}

QUY TẮC CẤM VĂN MẪU & ĐỊNH DẠNG CHỮ (RẤT QUAN TRỌNG):
1. Đúng 10 đoạn trong `lines` (tương ứng 1-1, 1-2, 2-1, 2-2, 3-1, 3-2, 4-1, 4-2, 5-1, 5-2).
2. MỖI đoạn dài từ 60 đến 67 từ (giới hạn cứng 56–70 từ).
3. CHỈ DÙNG VĂN NÓI ĐỜI THƯỜNG & DẤU CÂU TỰ NHIÊN:
   - Giữ đủ dấu phẩy, dấu chấm để giọng AI ngắt hơi tự nhiên.
   - TUYỆT ĐỐI CẤM các cụm từ văn mẫu quảng cáo sáo rỗng: 'cơ hội sở hữu', 'chân ái', 'làm mưa làm gió', 'người bạn đồng hành lý tưởng', 'mang cả thế giới', 'tuyệt phẩm', 'đỉnh cao', 'sở hữu ngay'.
   - KHÔNG có bất kỳ chữ số `0-9` nào (viết chữ hết: `hai trăm nghìn`, `bốn phẩy bảy sao`, `hơn ba nghìn tám trăm lượt bán`, `khổ a bốn`).
   - KHÔNG dùng emoji, dấu gạch đầu dòng, `*`, `#`, `/`, ngoặc kép thừa.
4. KHÔNG dùng từ thô tục hay cam kết vi phạm chính sách TikTok (`má chúng nó`, `đớp quá sâu`, `rẻ nhất sàn`, `tốt nhất thị trường`, `100% khỏi`).

Trả về DUY NHẤT JSON đúng schema:
{{
  "folder_number": "{folder_num}",
  "product_name": "Tên sản phẩm ngắn gọn tiếng Việt",
  "scene_prompts": []{schema_extra},
  "lines": ["1-1...", "1-2...", "...đủ 10 phần..."]
}}"""


def _load_image_parts(paths: list[Path], labeled: bool = False) -> list[Any]:
    parts: list[Any] = []
    for p in paths:
        role = crop_mod.classify_role(p.name)
        if labeled:
            parts.append(f"[Ảnh thuộc nhóm {role.upper()} | Tên file bắt buộc: {p.name}]")
        ext = p.suffix.lower()
        mime = "image/png" if ext == ".png" else ("image/webp" if ext == ".webp" else "image/jpeg")
        parts.append(types.Part.from_bytes(data=p.read_bytes(), mime_type=mime))
    return parts


def _parse_json(raw_text: str) -> dict[str, Any]:
    s = raw_text.find("{")
    e = raw_text.rfind("}")
    if s == -1 or e <= s:
        raise ValueError("Gemini khong tra ve JSON hop le.")
    return json.loads(raw_text[s : e + 1])


def _check_extra_quality(
    data: dict[str, Any],
    channel: str,
    mode: str = "V2-OK",
    valid_names: set[str] | None = None,
) -> list[str]:
    """Check QA limits, cliches, channel pronouns, repeated price anchors, and Storyboard-Auto bindings."""
    lines = [str(x).strip() for x in data.get("lines", [])]
    warnings = qa_mod.qa_check_lines(lines)
    price_anchors: list[str] = []
    for idx, raw_line in enumerate(lines):
        pair = (idx // 2) + 1
        part = (idx % 2) + 1
        label = f"{pair}-{part}"
        low = raw_line.lower()
        for cliche in CLICHE_PHRASES:
            if cliche in low:
                warnings.append(f"Dong {label}: Dung cum van mau sao rong '{cliche}'.")
        if channel == "tui_xach" and "anh chị" in low:
            warnings.append(f"Dong {label}: Nganh tui xach nhung bi lan tu 'anh chi' (phai dung 'cac bac' hoac 'cac chi em').")
        if part == 1 and "giá không phải" in low:
            seg = low.split("giá không phải", 1)[1].split("mỗi tài khoản", 1)[0].strip()
            price_anchors.append(seg)

    if len(price_anchors) >= 2 and len(set(price_anchors)) < min(4, len(price_anchors)):
        warnings.append("Cac phan 1 dang bi lap moc gia giong nhau (can 5 cap moc gia khac nhau).")

    if mode == "Storyboard-Auto":
        scenes = [str(x).strip() for x in data.get("scene_prompts", [])]
        if len(scenes) != 10:
            warnings.append(f"Storyboard-Auto can dung 10 scene_prompts (hien co {len(scenes)}).")
        else:
            for idx, sc in enumerate(scenes):
                pair = (idx // 2) + 1
                part = (idx % 2) + 1
                low_sc = sc.lower()
                if "ảnh 1" not in low_sc or "ảnh 3" not in low_sc or "ảnh 4" not in low_sc:
                    warnings.append(f"scene_prompts[{pair}-{part}]: Phai ghi ro ca 'Anh 1-2', 'Anh 3' va 'Anh 4 Last Frame' trong 3 buoc.")

        clips = data.get("clip_images", [])
        if not isinstance(clips, list) or len(clips) != 10:
            warnings.append(f"Storyboard-Auto can dung 10 clip_images (hien co {len(clips) if isinstance(clips, list) else 0}).")
        elif valid_names:
            for idx, row in enumerate(clips):
                pair = (idx // 2) + 1
                part = (idx % 2) + 1
                if not isinstance(row, list) or len(row) != 4:
                    warnings.append(f"clip_images[{pair}-{part}]: Phai gom dung 4 ten file anh [SOLO1, SOLO2, ACT, MOD].")
                    continue
                for name in row:
                    if str(name).strip() not in valid_names:
                        warnings.append(f"clip_images[{pair}-{part}]: Ten file '{name}' khong co trong danh sach anh dau vao {sorted(valid_names)}.")

    return warnings


def _generate_with_fallback(
    client: genai.Client,
    model_name: str,
    contents: list[Any],
    temperature: float,
) -> tuple[str, str]:
    """Call Gemini generate_content, falling back cleanly on 404/503/429 transient errors."""
    candidates = [model_name, *[m for m in MODEL_FALLBACKS if m != model_name]]
    last_err: Exception | None = None
    for candidate in candidates:
        try:
            resp = client.models.generate_content(
                model=candidate,
                contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=temperature,
                ),
            )
            return (resp.text or ""), candidate
        except Exception as exc:
            msg = str(exc)
            if any(k in msg for k in ("404", "NOT_FOUND", "503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED")):
                print(f"  [FALLBACK] {candidate} unavailable ({msg.splitlines()[0][:90]}), trying next...")
                last_err = exc
                continue
            raise
    raise RuntimeError(f"Tat ca model Gemini deu ban hoac loi: {last_err}")


def generate_and_qa(
    api_key: str,
    model_name: str,
    image_paths: list[Path],
    prompt: str,
    channel: str,
    mode: str = "V2-OK",
    max_retries: int = 2,
) -> tuple[dict[str, Any], list[str], str]:
    """Call Gemini API with images, then auto-repair any lines/bindings that fail QA/style checks."""
    client = genai.Client(api_key=api_key)
    img_parts = _load_image_parts(image_paths, labeled=(mode == "Storyboard-Auto"))
    valid_names = {p.name for p in image_paths}

    raw_text, used_model = _generate_with_fallback(client, model_name, [*img_parts, prompt], 0.7)
    data = _parse_json(raw_text)
    warnings = _check_extra_quality(data, channel, mode=mode, valid_names=valid_names)

    attempt = 0
    while warnings and attempt < max_retries:
        attempt += 1
        fix_prompt = (
            "Các mục dưới đây bị lỗi kiểm tra QA/văn phong/ghép ảnh. Hãy CHỈ sửa lại đúng các mục bị lỗi sao cho hết toàn bộ cảnh báo "
            "(đạt chuẩn 60–67 từ mỗi dòng, giữ đủ dấu phẩy/chấm, không có chữ số 0-9, đổi 5 cặp mốc giá khác nhau, nhất quán xưng hô, bỏ sạch từ văn mẫu"
            + (", đủ 10 scene_prompts 3 bước và 10 clip_images 4 ảnh đúng tên file" if mode == "Storyboard-Auto" else "")
            + "), giữ nguyên các dòng đã đạt.\n\n"
            f"Danh sách lỗi:\n" + "\n".join(f"- {w}" for w in warnings) + "\n\n"
            f"JSON hiện tại:\n{json.dumps(data, ensure_ascii=False, indent=2)}\n\n"
            "Trả về lại toàn bộ JSON đã sửa hoàn chỉnh."
        )
        fix_text, used_model = _generate_with_fallback(client, used_model, [fix_prompt], 0.45)
        data = _parse_json(fix_text)
        warnings = _check_extra_quality(data, channel, mode=mode, valid_names=valid_names)

    data["lines"] = [str(x).strip() for x in data.get("lines", [])]
    return data, warnings, used_model


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate TikTok 15s scripts from product images via Gemini API.")
    parser.add_argument("--images", nargs="*", default=[], help="1-3 product image paths.")
    parser.add_argument("--image-dir", default="", help="Folder containing product images.")
    parser.add_argument("--channel", choices=("tui_xach", "gia_dung"), default="gia_dung", help="Target niche.")
    parser.add_argument("--mode", choices=("V2-OK", "V3-Win", "Storyboard-Auto"), default="V2-OK", help="Script/Excel template mode (default: V2-OK).")
    parser.add_argument("--folder", default="01", help="Folder number for Excel.")
    parser.add_argument("--product", default="", help="Optional product name hint.")
    parser.add_argument("--price", default="", help="Optional displayed price hint.")
    parser.add_argument("--extra", default="", help="Optional extra product specs/trust notes.")
    parser.add_argument("--model", default="gemini-3-flash-preview", help="Gemini model name (default: gemini-3-flash-preview).")
    parser.add_argument("--api-key", default="", help="Optional explicit Gemini API key.")
    parser.add_argument("--out", required=True, help="Output JSON path.")
    parser.add_argument("--write-excel", action="store_true", help="Write directly to Excel after generating.")
    parser.add_argument("--review", action="store_true", help="Launch 1-page Review Studio UI with smart-cropped images + generated scripts.")
    parser.add_argument("--raw-dir", default="", help="Folder of Flow images for --review (defaults to --image-dir).")
    parser.add_argument("--base-dir", default="", help="Channel BaseDir for --review export (defaults to parent of --raw-dir).")
    parser.add_argument("--port", type=int, default=8765, help="Local port for --review.")
    parser.add_argument("--excel", default=r"D:\OneDrive\kenh tiktok\Tui xach\FORM LAM video 15s.xlsx", help="Excel workbook path.")
    args = parser.parse_args()

    api_key = resolve_gemini_api_key(args.api_key)
    img_paths = collect_images(args.images, args.image_dir, mode=args.mode)
    prompt = build_prompt(
        args.channel,
        args.mode,
        args.folder,
        args.product,
        args.price,
        args.extra,
        image_names=[p.name for p in img_paths],
    )

    print(f"GEMINI_GEN: model={args.model} | mode={args.mode} | channel={args.channel} | images={[p.name for p in img_paths]}")
    data, warnings, used_model = generate_and_qa(api_key, args.model, img_paths, prompt, args.channel, mode=args.mode)

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"SAVED_JSON: {out_path} | used_model={used_model} | product={data.get('product_name', '')} | lines={len(data.get('lines', []))} | warnings={len(warnings)}")
    for w in warnings:
        print(f"  [WARN] {w}")

    for i, line in enumerate(data.get("lines", []), start=1):
        pair = (i - 1) // 2 + 1
        part = 2 if i % 2 == 0 else 1
        print(f"  [{pair}-{part} | {len(line.split())}w] {line}")

    if args.write_excel:
        writer = SCRIPT_DIR / "excel_v2ok_writer.py"
        subprocess.run(
            [sys.executable, str(writer), "--script-json", str(out_path), "--excel", args.excel, "--sheet", args.mode],
            check=True,
        )

    if args.review:
        review_script = SCRIPT_DIR / "smart_crop_and_review.py"
        raw_dir = args.raw_dir or args.image_dir or str(img_paths[0].parent)
        base_dir = args.base_dir or str(Path(raw_dir).resolve().parent)
        subprocess.run(
            [
                sys.executable,
                str(review_script),
                "--input-dir",
                raw_dir,
                "--base-dir",
                base_dir,
                "--folder",
                args.folder,
                "--script-json",
                str(out_path),
                "--excel",
                args.excel,
                "--sheet",
                args.mode,
                "--serve",
                "--port",
                str(args.port),
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
