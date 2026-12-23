#!/usr/bin/env python3
"""
Generate 5 pairs (10 lines) of TikTok 15s Vietnamese scripts directly from product images
using the external Gemini API (google-genai) so Antigravity spends ZERO vision/writing tokens.
Supports both V2-OK (production stable) and V3-Win (Kalodata experimental) standards,
with automatic QA validation + auto-retry fix loop.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import excel_v2ok_writer as qa_mod  # noqa: E402

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")
DEFAULT_ENV_CANDIDATES = (
    SCRIPT_DIR.parent / ".env",
    Path(r"D:\OneDrive\kenh tiktok\AI_Storyboard_Studio\.env"),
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


def collect_images(images_arg: list[str], image_dir_arg: str) -> list[Path]:
    """Collect up to 3 clean product images from explicit paths or a folder."""
    selected: list[Path] = []
    for item in images_arg:
        p = Path(item).resolve()
        if p.is_file():
            selected.append(p)
    if not selected and image_dir_arg:
        d = Path(image_dir_arg).resolve()
        if not d.is_dir():
            raise SystemExit(f"Khong tim thay thu muc anh: {d}")
        # Prefer 1.png, 2.png, 3.png if present
        fixed = [d / f"{i}.png" for i in (1, 2, 3) if (d / f"{i}.png").is_file()]
        if fixed:
            selected = fixed
        else:
            all_imgs = sorted([p for p in d.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
            selected = all_imgs[:3]
    if not selected:
        raise SystemExit("Can it nhat 1 anh san pham (--images hoac --image-dir).")
    return selected[:3]


def build_prompt(
    channel: str,
    mode: str,
    folder_num: str,
    product_hint: str,
    price_hint: str,
    extra_notes: str,
) -> str:
    """Build strict Gemini prompt matching V2-OK or V3-Win standard."""
    niche_desc = (
        "Túi xách / Thời trang (xưng 'em', gọi 'các bác' hoặc 'các chị em mình'; nhấn phom dáng, chất vải/da, ngăn chứa, đeo đi học/đi làm/đi chơi)."
        if channel == "tui_xach"
        else "Gia dụng đời sống (xưng 'em', gọi 'anh chị' hoặc 'các mẹ'; nhấn sự tiện lợi trong nhà/bếp, độ bền, tiết kiệm thời gian)."
    )

    if mode == "V3-Win":
        structure_rules = """
CHUẨN KỊCH BẢN V3-Win (5 cặp = 10 đoạn thoại):
- Phần 1 (các dòng lẻ 1-1, 2-1, 3-1, 4-1, 5-1):
  + Giây 0-4: Dùng 5 hook KHÁC NHAU hoàn toàn giữa 5 cặp (1: Lợi ích/Combo, 2: Tổng kho xả giá, 3: So sánh mua ngoài tiệm, 4: Nỗi đau đồ cũ bất tiện, 5: Kết quả bất ngờ). KHÔNG dùng câu sáo rỗng "Khoan lướt vội, shop mới mở".
  + Giây 4-10 (GIỮA phần 1): Đưa neo giá lên sớm: "giá không phải [mốc A cao hơn] hay [mốc B cao hơn] đâu, mỗi tài khoản sẽ thấy một mức giá ưu đãi khác nhau nhé" (KHÔNG nói ra giá thật).
  + Giây 10-15: Chốt chất liệu/thông số thật nổi bật dẫn sang phần 2.
- Phần 2 (các dòng chẵn 1-2, 2-2, 3-2, 4-2, 5-2):
  + Mô tả cận chi tiết + tình huống sử dụng thực tế cụ thể + điểm tựa uy tín (nếu có thật trong ảnh như số lượt bán, số sao, freeship, đổi trả) + CTA bấm giỏ hàng góc trái.
- Đồng thời sinh thêm mảng `scene_prompts` gồm đúng 10 mô tả cảnh quay ngắn gọn (mỗi câu 18-30 từ) biến hóa cho 10 clip (xoay vòng tổng kho, POV tay mở/test, đeo/dùng thực tế)."""
    else:
        structure_rules = """
CHUẨN KỊCH BẢN V2-OK (5 cặp = 10 đoạn thoại):
- Phần 1 (các dòng lẻ 1-1, 2-1, 3-1, 4-1, 5-1):
  + Hook mở đầu tự nhiên (5 hook KHÁC NHAU giữa 5 cặp: vấn đề khách gặp, đổi thói quen cũ, ưu đãi hôm nay, so sánh giá, trợ giá sàn).
  + Tên sản phẩm + 3 đến 4 thông số/công năng thật nhìn thấy trong ảnh.
  + Kết bằng công thức neo giá ĐỦ 2 MỐC GIẢM DẦN ở cả 5 cặp: "Giá không phải [mốc A cao hơn], [mốc B cao hơn] cũng không, mỗi tài khoản anh chị thấy một mức giá khác nhau nhé." (KHÔNG nói ra giá thật).
- Phần 2 (các dòng chẵn 1-2, 2-2, 3-2, 4-2, 5-2):
  + Thiết kế, chất liệu, cách dùng thực tế trong đời sống (mỗi cặp nhấn một góc khác nhau) + chính sách/uy tín nếu có thật trong ảnh + CTA: "Anh chị bấm ngay nút mua màu đỏ bên dưới để chốt đơn trước khi hết ưu đãi nhé."
- Mảng `scene_prompts` để rỗng `[]`."""

    return f"""Bạn là chuyên gia viết lời thoại video review bán hàng TikTok Shop 15 giây (đọc bằng giọng AI Việt).
Quan sát kỹ các hình ảnh sản phẩm đính kèm để lấy ĐÚNG thông tin thật (tên sản phẩm, chất liệu, kích thước, màu sắc, giá bán hiển thị nếu có, lượt bán/đánh giá nếu có). Tuyệt đối KHÔNG bịa tính năng không có trong ảnh hoặc ghi chú.

Ngành hàng: {niche_desc}
Thông tin bổ sung từ người dùng:
- Folder số: {folder_num}
- Tên SP gợi ý: {product_hint or "(tự nhận diện chính xác từ ảnh)"}
- Giá bán tham khảo: {price_hint or "(lấy từ ảnh nếu có; dùng để suy ra 2 mốc giá cao hơn khi neo giá)"}
- Ghi chú thêm: {extra_notes or "Không có"}

{structure_rules}

QUY TẮC BẮT BUỘC VỀ CHỮ & SỐ TỪ (RẤT QUAN TRỌNG):
1. Đúng 10 đoạn trong `lines` (tương ứng 1-1, 1-2, 2-1, 2-2, 3-1, 3-2, 4-1, 4-2, 5-1, 5-2).
2. MỖI đoạn phải dài từ 60 đến 67 từ (tuyệt đối nằm trong khoảng 56–70 từ).
3. CHỈ DÙNG CHỮ THUẦN TIẾNG VIỆT & DẤU CÂU TỰ NHIÊN:
   - Giữ đủ dấu phẩy, dấu chấm đúng nhịp nói để giọng AI ngắt hơi tự nhiên (không viết một mạch không dấu chấm phẩy).
   - KHÔNG có bất kỳ chữ số `0-9` nào (ví dụ: viết `hai trăm nghìn`, `bốn phẩy bảy sao`, `mười lăm ngày`, `khổ a bốn`, `ba trăm sáu mươi độ`).
   - KHÔNG dùng emoji, dấu gạch đầu dòng, dấu `*`, `#`, `/`, ngoặc kép thừa.
4. KHÔNG dùng từ thô tục hay cam kết vi phạm chính sách TikTok (`má chúng nó`, `đớp quá sâu`, `rẻ nhất sàn`, `tốt nhất thị trường`, `100% khỏi`).

Trả về DUY NHẤT JSON đúng schema:
{{
  "folder_number": "{folder_num}",
  "product_name": "Tên sản phẩm ngắn gọn tiếng Việt",
  "scene_prompts": ["..."],
  "lines": ["1-1...", "1-2...", "...đủ 10 phần..."]
}}"""


def _load_image_parts(paths: list[Path]) -> list[types.Part]:
    parts: list[types.Part] = []
    for p in paths:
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


MODEL_FALLBACKS = (
    "gemini-3-flash-preview",
    "gemini-flash-latest",
    "gemini-3.1-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-3.5-flash-lite",
)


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
    max_retries: int = 2,
) -> tuple[dict[str, Any], list[str], str]:
    """Call Gemini API with images, then auto-repair any lines that fail QA word/digit checks."""
    client = genai.Client(api_key=api_key)
    img_parts = _load_image_parts(image_paths)

    raw_text, used_model = _generate_with_fallback(client, model_name, [*img_parts, prompt], 0.7)
    data = _parse_json(raw_text)
    lines = [str(x).strip() for x in data.get("lines", [])]
    warnings = qa_mod.qa_check_lines(lines)

    attempt = 0
    while warnings and attempt < max_retries:
        attempt += 1
        fix_prompt = (
            "Các dòng thoại dưới đây bị lỗi kiểm tra QA. Hãy CHỈ sửa lại đúng các dòng bị lỗi sao cho hết toàn bộ cảnh báo "
            "(đạt chuẩn 60–67 từ mỗi dòng, TUYỆT ĐỐI không còn bất kỳ chữ số 0-9 hay ký tự đặc biệt nào), giữ nguyên các dòng đã đạt.\n\n"
            f"Danh sách lỗi:\n" + "\n".join(f"- {w}" for w in warnings) + "\n\n"
            f"JSON hiện tại:\n{json.dumps(data, ensure_ascii=False, indent=2)}\n\n"
            "Trả về lại toàn bộ JSON đã sửa hoàn chỉnh."
        )
        fix_text, used_model = _generate_with_fallback(client, used_model, [fix_prompt], 0.4)
        data = _parse_json(fix_text)
        lines = [str(x).strip() for x in data.get("lines", [])]
        warnings = qa_mod.qa_check_lines(lines)

    data["lines"] = lines
    return data, warnings, used_model


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate TikTok 15s scripts from product images via Gemini API.")
    parser.add_argument("--images", nargs="*", default=[], help="1-3 product image paths.")
    parser.add_argument("--image-dir", default="", help="Folder containing product images (e.g. giai nen/<NN>).")
    parser.add_argument("--channel", choices=("tui_xach", "gia_dung"), default="gia_dung", help="Target niche.")
    parser.add_argument("--mode", choices=("V2-OK", "V3-Win"), default="V2-OK", help="Script/Excel template mode.")
    parser.add_argument("--folder", default="01", help="Folder number for Excel.")
    parser.add_argument("--product", default="", help="Optional product name hint.")
    parser.add_argument("--price", default="", help="Optional displayed price hint.")
    parser.add_argument("--extra", default="", help="Optional extra product specs/trust notes.")
    parser.add_argument("--model", default="gemini-3-flash-preview", help="Gemini model name (default: gemini-3-flash-preview).")
    parser.add_argument("--api-key", default="", help="Optional explicit Gemini API key.")
    parser.add_argument("--out", required=True, help="Output JSON path.")
    parser.add_argument("--write-excel", action="store_true", help="Write directly to Excel after generating.")
    parser.add_argument("--excel", default=r"D:\OneDrive\kenh tiktok\Tui xach\FORM LAM video 15s.xlsx", help="Excel workbook path.")
    args = parser.parse_args()

    api_key = resolve_gemini_api_key(args.api_key)
    img_paths = collect_images(args.images, args.image_dir)
    prompt = build_prompt(args.channel, args.mode, args.folder, args.product, args.price, args.extra)

    print(f"GEMINI_GEN: model={args.model} | mode={args.mode} | channel={args.channel} | images={[p.name for p in img_paths]}")
    data, warnings, used_model = generate_and_qa(api_key, args.model, img_paths, prompt)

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


if __name__ == "__main__":
    main()
