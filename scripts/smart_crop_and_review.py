#!/usr/bin/env python3
"""
Smart-crop AI images (cleanly remove bottom AI watermark/empty strip, frame subject prominently in 9:16 1080x1920)
and launch a 1-page interactive Review Studio (Images + Dialogue Script Editor) before running Bot Tele.
"""

from __future__ import annotations

import argparse
import html
import http.server
import json
import re
import shutil
import socketserver
import subprocess
import sys
import threading
import urllib.parse
import webbrowser
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps

TARGET_RATIO = 9 / 16
TARGET_SIZE = (1080, 1920)
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")

BANNED_PHRASES = (
    "má chúng nó",
    "đớp quá sâu",
    "100% khỏi",
    "tốt nhất thị trường",
    "duy nhất việt nam",
    "rẻ nhất sàn",
)


def classify_role(filename: str) -> str:
    """Classify an image file as 'solo' (product-only), 'act' (action/POV proof), or 'model' (presenter Last Frame)."""
    low = filename.lower()
    if "_solo_" in low or "product_solo" in low or re.match(r"^(solo_\d+|[123])\.(png|jpg|jpeg|webp)$", low):
        return "solo"
    if (
        "_act_" in low
        or "action_proof" in low
        or re.match(r"^act_\d+\.(png|jpg|jpeg|webp)$", low)
        or any(
            k in low
            for k in (
                "pov_action",
                "opening_",
                "adjusting_",
                "testing_",
                "pouring_",
                "hands_",
                "hand_",
                "closeup_use",
                "usage_",
            )
        )
    ):
        return "act"
    if (
        "_model_" in low
        or "_mod_" in low
        or "model_frame" in low
        or re.match(r"^(mod|girl)_\d+\.(png|jpg|jpeg|webp)$", low)
        or any(
            k in low
            for k in (
                "warehouse_crowd",
                "lifestyle_action",
                "store_review",
                "factory_review",
                "free_review",
                "woman_",
                "girl_",
                "man_",
                "person_",
            )
        )
    ):
        return "model"
    # Descriptive product-only Flow filenames (e.g. Crossbody_bag_on_studio_tabletop_xxx.png)
    return "solo"


def _compute_saliency_box(arr_rgb: np.ndarray, role: str) -> tuple[int, int, int, int]:
    """Estimate salient subject/product bounding box (x1, y1, x2, y2) on a watermark-trimmed image."""
    h, w, _ = arr_rgb.shape
    scale = min(1.0, 240.0 / max(h, w))
    sh, sw = max(32, int(round(h * scale))), max(32, int(round(w * scale)))
    small = Image.fromarray(arr_rgb).resize((sw, sh), Image.BILINEAR)
    s_arr = np.asarray(small, dtype=np.float32)

    gx = np.abs(np.diff(s_arr, axis=1, prepend=s_arr[:, :1, :])).mean(axis=2)
    gy = np.abs(np.diff(s_arr, axis=0, prepend=s_arr[:1, :, :])).mean(axis=2)
    edges = np.hypot(gx, gy)

    border_pixels = np.concatenate(
        [
            s_arr[: max(2, sh // 16), :, :].reshape(-1, 3),
            s_arr[:, : max(2, sw // 16), :].reshape(-1, 3),
            s_arr[:, -max(2, sw // 16) :, :].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_med = np.median(border_pixels, axis=0)
    color_dist = np.linalg.norm(s_arr - bg_med, axis=2)

    e_norm = edges / (np.percentile(edges, 98) + 1e-5)
    c_norm = color_dist / (np.percentile(color_dist, 98) + 1e-5)

    yy = np.linspace(0.0, 1.0, sh)[:, None]
    xx = np.linspace(0.0, 1.0, sw)[None, :]
    center_x_prior = 1.0 - 0.35 * np.abs(xx - 0.5) * 2.0
    if role == "solo":
        sal = (0.55 * c_norm + 0.45 * e_norm) * center_x_prior
    elif role == "act":
        top_bias = np.where(yy < 0.82, 1.0, 0.45)
        sal = (0.65 * e_norm + 0.35 * c_norm) * center_x_prior * top_bias
    else:
        top_bias = np.where(yy < 0.78, 1.0, 0.40)
        sal = (0.72 * e_norm + 0.28 * c_norm) * center_x_prior * top_bias

    thresh = np.percentile(sal, 78 if role == "solo" else 74)
    ys, xs = np.where(sal >= thresh)

    if len(xs) < 12:
        return (0, 0, w, h)

    x1 = int(np.percentile(xs, 2) / scale)
    x2 = int(np.percentile(xs, 98) / scale)
    y1 = int(np.percentile(ys, 1 if role == "model" else 2) / scale)
    y2 = int(np.percentile(ys, 98) / scale)

    if (x2 - x1) < w * 0.22 or (y2 - y1) < h * 0.22:
        return (0, 0, w, h)
    return (max(0, x1), max(0, y1), min(w, x2), min(h, y2))


def smart_crop_image(
    src_path: Path,
    out_path: Path,
    bottom_trim_pct: float = 0.14,
    max_zoom: float = 1.25,
    offset_x: float = 0.0,
    offset_y: float = 0.0,
    resize_to: tuple[int, int] | None = TARGET_SIZE,
) -> dict[str, Any]:
    """
    Remove bottom AI watermark/strip (default 14% to clear Google Flow/Gemini sparkle),
    locate salient subject, frame 9:16 cleanly with optional manual zoom/pan offsets,
    and save high-res output.
    """
    role = classify_role(src_path.name)
    bottom_trim_pct = max(0.0, min(0.45, float(bottom_trim_pct)))
    max_zoom = max(1.0, min(2.2, float(max_zoom)))
    offset_x = max(-0.5, min(0.5, float(offset_x)))
    offset_y = max(-0.5, min(0.5, float(offset_y)))

    with Image.open(src_path) as raw_img:
        img = ImageOps.exif_transpose(raw_img).convert("RGB")
        w, h = img.size

        trim_px = max(0, min(int(h * 0.45), int(round(h * bottom_trim_pct))))
        clean_h = h - trim_px
        clean_img = img.crop((0, 0, w, clean_h))

        arr = np.asarray(clean_img)
        sx1, sy1, sx2, sy2 = _compute_saliency_box(arr, role)

        pad_x = int(round((sx2 - sx1) * (0.14 if role == "solo" else 0.10)))
        pad_top = int(round((sy2 - sy1) * (0.14 if role == "solo" else 0.12)))
        pad_bot = int(round((sy2 - sy1) * (0.14 if role == "solo" else 0.10)))

        bx1 = max(0, sx1 - pad_x)
        bx2 = min(w, sx2 + pad_x)
        by1 = max(0, sy1 - pad_top)
        by2 = min(clean_h, sy2 + pad_bot)

        # Maximum 9:16 box that fits inside (w, clean_h)
        max_crop_h = clean_h
        max_crop_w = int(round(max_crop_h * TARGET_RATIO))
        if max_crop_w > w:
            max_crop_w = w
            max_crop_h = int(round(max_crop_w / TARGET_RATIO))

        # Target box covering salient area, capped by max_zoom
        req_w = bx2 - bx1
        req_h = by2 - by1
        if req_w / max(1, req_h) > TARGET_RATIO:
            crop_w = req_w
            crop_h = int(round(crop_w / TARGET_RATIO))
        else:
            crop_h = req_h
            crop_w = int(round(crop_h * TARGET_RATIO))

        target_zoom_w = int(round(max_crop_w / max_zoom))
        target_zoom_h = int(round(max_crop_h / max_zoom))

        # Honor explicit zoom preference when tighter, or keep salient region safe
        crop_w = max(min(crop_w, max_crop_w), target_zoom_w)
        crop_h = int(round(crop_w / TARGET_RATIO))
        if crop_w > max_crop_w or crop_h > max_crop_h:
            crop_w, crop_h = max_crop_w, max_crop_h

        # Apply center + user pan offset
        cx = (bx1 + bx2) // 2 + int(round(offset_x * (w - crop_w)))
        cy = (by1 + by2) // 2 + int(round(offset_y * (clean_h - crop_h)))

        left = max(0, min(w - crop_w, cx - crop_w // 2))
        top = max(0, min(clean_h - crop_h, cy - crop_h // 2))

        if role == "model" and offset_y == 0.0 and top > by1:
            top = max(0, by1)

        cropped = clean_img.crop((left, top, left + crop_w, top + crop_h))
        if resize_to:
            cropped = cropped.resize(resize_to, Image.LANCZOS)

        out_path.parent.mkdir(parents=True, exist_ok=True)
        ext = out_path.suffix.lower()
        if ext in (".jpg", ".jpeg"):
            cropped.save(out_path, quality=95, subsampling=0)
        elif ext == ".webp":
            cropped.save(out_path, quality=95)
        else:
            cropped.save(out_path)

        zoom_applied = round(max_crop_w / max(1, crop_w), 2)
        return {
            "source": src_path.name,
            "output": out_path.name,
            "role": role,
            "orig_size": [w, h],
            "crop_box": [int(left), int(top), int(left + crop_w), int(top + crop_h)],
            "zoom": zoom_applied,
            "bottom_trim_pct": round(bottom_trim_pct, 3),
            "max_zoom": round(max_zoom, 2),
            "offset_x": round(offset_x, 2),
            "offset_y": round(offset_y, 2),
        }


def process_folder(
    input_dir: Path,
    cropped_dir: Path,
    bottom_trim: float,
    max_zoom: float,
) -> list[dict[str, Any]]:
    """Smart-crop all supported images in input_dir and return metadata records."""
    order_map = {"solo": 0, "act": 1, "model": 2}
    files = sorted(
        [p for p in input_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS],
        key=lambda p: (order_map.get(classify_role(p.name), 9), p.name.lower()),
    )
    records: list[dict[str, Any]] = []
    for p in files:
        out_name = p.stem + ".png"
        out_path = cropped_dir / out_name
        meta = smart_crop_image(p, out_path, bottom_trim_pct=bottom_trim, max_zoom=max_zoom)
        meta["raw_rel"] = p.name
        meta["crop_rel"] = out_name
        records.append(meta)
    return records


def build_picker_html(
    records: list[dict[str, Any]],
    target_dir: str,
    folder_num: str,
    script_payload: dict[str, Any] | None = None,
    excel_path: str = r"D:\OneDrive\kenh tiktok\Tui xach\FORM LAM video 15s.xlsx",
    sheet_name: str = "V2-OK",
) -> str:
    """Render a standalone 1-page interactive Review Studio (Images + Script Editor)."""
    records_json = json.dumps(records, ensure_ascii=False)
    script_json = json.dumps(
        script_payload
        or {
            "folder_number": folder_num,
            "product_name": "",
            "scene_prompts": [""] * 10,
            "lines": [""] * 10,
            "clip_images": [],
        },
        ensure_ascii=False,
    )
    safe_target = html.escape(target_dir)
    safe_folder = html.escape(folder_num)
    safe_excel = html.escape(excel_path)
    safe_sheet = html.escape(sheet_name)
    banned_json = json.dumps(list(BANNED_PHRASES), ensure_ascii=False)

    return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Bảng Duyệt Ảnh & Kịch Bản - Folder {safe_folder}</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background: #0f1115; color: #f1f5f9; }}
    header {{ position: sticky; top: 0; z-index: 30; background: #161922f2; backdrop-filter: blur(8px); border-bottom: 1px solid #2a3040; padding: 12px 20px; display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; }}
    .title {{ font-size: 16px; font-weight: 700; }}
    .sub {{ font-size: 12px; color: #94a3b8; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
    input[type="text"], select, textarea {{ background: #0b0d12; color: #fff; border: 1px solid #334155; border-radius: 8px; padding: 6px 10px; font-size: 13px; font-family: inherit; }}
    button {{ cursor: pointer; border: none; border-radius: 8px; padding: 8px 14px; font-size: 13px; font-weight: 600; transition: 0.15s; }}
    .btn-primary {{ background: #2563eb; color: #fff; }}
    .btn-primary:hover {{ background: #1d4ed8; }}
    .btn-sec {{ background: #1e293b; color: #e2e8f0; border: 1px solid #334155; }}
    .btn-sec:hover {{ background: #334155; }}
    .btn-green {{ background: #16a34a; color: #fff; }}
    .btn-green:hover {{ background: #15803d; }}
    .tabs {{ display: flex; gap: 8px; padding: 12px 20px 0; max-width: 1480px; margin: 0 auto; }}
    .tab-btn {{ background: #171b24; color: #94a3b8; border: 1px solid #262d3d; border-radius: 10px 10px 0 0; padding: 10px 18px; font-size: 14px; }}
    .tab-btn.active {{ background: #1e293b; color: #fff; border-bottom-color: #3b82f6; border-top: 2px solid #3b82f6; }}
    main {{ max-width: 1480px; margin: 0 auto; padding: 14px 20px 70px; }}
    .section-head {{ display: flex; align-items: center; justify-content: space-between; margin: 18px 0 10px; padding-bottom: 6px; border-bottom: 1px solid #232836; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(235px, 1fr)); gap: 14px; }}
    .card {{ background: #171b24; border: 2px solid #262d3d; border-radius: 14px; overflow: hidden; display: flex; flex-direction: column; transition: 0.15s; }}
    .card.sel-solo {{ border-color: #f59e0b; box-shadow: 0 0 0 2px #f59e0b44; }}
    .card.sel-act {{ border-color: #10b981; box-shadow: 0 0 0 2px #10b98144; }}
    .card.sel-model {{ border-color: #3b82f6; box-shadow: 0 0 0 2px #3b82f644; }}
    .thumb-wrap {{ position: relative; aspect-ratio: 9/16; background: #090b0f; cursor: pointer; overflow: hidden; }}
    .thumb-wrap img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
    .badge-num {{ position: absolute; top: 8px; left: 8px; padding: 4px 9px; border-radius: 999px; font-size: 12px; font-weight: 700; background: #000b; color: #fff; }}
    .sel-solo .badge-num {{ background: #f59e0b; color: #111; }}
    .sel-act .badge-num {{ background: #10b981; color: #052e16; }}
    .sel-model .badge-num {{ background: #3b82f6; color: #fff; }}
    .storyboard-strip {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; margin-bottom: 8px; }}
    .sb-slot {{ display: flex; flex-direction: column; gap: 3px; align-items: center; font-size: 10.5px; color: #94a3b8; }}
    .sb-slot img {{ width: 100%; aspect-ratio: 9/16; border-radius: 6px; object-fit: cover; border: 1px solid #334155; background: #090b0f; }}
    .sb-selects {{ display: flex; gap: 6px; flex-wrap: wrap; align-items: center; font-size: 11.5px; color: #cbd5e1; margin-bottom: 6px; }}
    .meta {{ padding: 10px; font-size: 11.5px; color: #cbd5e1; display: flex; flex-direction: column; gap: 6px; }}
    .fname {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-weight: 600; color: #f8fafc; }}
    .slider-row {{ display: flex; align-items: center; justify-content: space-between; gap: 6px; font-size: 11px; }}
    .slider-row input[type="range"] {{ flex: 1; accent-color: #3b82f6; }}
    .card-actions {{ display: flex; flex-wrap: wrap; gap: 5px; }}
    .mini-btn {{ padding: 4px 8px; font-size: 11px; border-radius: 6px; background: #262d3d; color: #e2e8f0; }}
    .mini-btn:hover {{ background: #384359; }}
    #statusBar {{ font-size: 13px; padding: 10px 14px; border-radius: 8px; background: #1e293b; color: #93c5fd; display: none; margin-bottom: 14px; border: 1px solid #3b82f655; }}
    .pair-card {{ background: #171b24; border: 1px solid #262d3d; border-radius: 14px; padding: 16px; margin-bottom: 14px; display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
    @media (max-width: 900px) {{ .pair-card {{ grid-template-columns: 1fr; }} }}
    .line-box {{ display: flex; flex-direction: column; gap: 8px; background: #12161f; padding: 12px; border-radius: 10px; border: 1px solid #222938; }}
    .clip-row {{ display: flex; gap: 12px; align-items: flex-start; }}
    .clip-thumb {{ width: 72px; aspect-ratio: 9/16; border-radius: 8px; object-fit: cover; border: 1px solid #334155; background: #090b0f; shrink: 0; }}
    .line-box textarea {{ width: 100%; min-height: 88px; line-height: 1.5; resize: vertical; }}
    .scene-input {{ width: 100%; min-height: 56px; line-height: 1.4; font-size: 12px; color: #cbd5e1; resize: vertical; }}
    .qa-ok {{ color: #4ade80; font-size: 12px; font-weight: 600; }}
    .qa-warn {{ color: #f87171; font-size: 12px; font-weight: 600; }}
    .hidden {{ display: none; }}
  </style>
</head>
<body>
<header>
  <div>
    <div class="title">Bảng Duyệt Ảnh & Kịch Bản (Trước khi tạo Video)</div>
    <div class="sub">1) Cắt sạch logo AI & chọn ảnh ưng ý • 2) Đọc sửa lời thoại cho "đã tai" • 3) Bấm Lưu & Xuất</div>
  </div>
  <div class="controls">
    <label class="sub">Folder: <input id="folderInput" type="text" value="{safe_folder}" style="width:54px" /></label>
    <label class="sub">Sheet: <select id="sheetInput" onchange="renderImages(); renderScripts();">
      <option value="Storyboard-Auto" {"selected" if safe_sheet=="Storyboard-Auto" else ""}>Storyboard-Auto (3 nhóm SOLO/ACT/MOD)</option>
      <option value="V2-OK" {"selected" if safe_sheet=="V2-OK" else ""}>V2-OK (Ổn định)</option>
      <option value="V3-Win" {"selected" if safe_sheet=="V3-Win" else ""}>V3-Win (Thử nghiệm)</option>
    </select></label>
    <label class="sub">Thư mục xuất: <input id="targetInput" type="text" value="{safe_target}" style="width:280px" /></label>
    <button class="btn-sec" onclick="autoSelectDefault()">Chọn nhanh Ảnh</button>
    <button class="btn-primary" onclick="exportAll(false)">Chỉ Xuất Ảnh</button>
    <button class="btn-green" onclick="exportAll(true)">Chốt Duyệt: Xuất Ảnh + Ghi Excel</button>
  </div>
</header>

<div class="tabs">
  <button id="tabBtnImg" class="tab-btn active" onclick="switchTab('img')">1. Duyệt & Chỉnh Cắt Ảnh (<span id="imgTabCount">0</span>)</button>
  <button id="tabBtnScript" class="tab-btn" onclick="switchTab('script')">2. Đọc & Sửa Kịch Bản Thoại (5 Cặp / 10 Câu)</button>
</div>

<main>
  <div id="statusBar"></div>

  <div id="panelImg">
    <div class="section-head">
      <h2 id="soloHeading">1. Nguyên liệu khóa Sản phẩm (SOLO_01..02)</h2>
      <span id="soloCount" class="sub">Đã chọn: 0</span>
    </div>
    <div id="soloGrid" class="grid"></div>

    <div class="section-head">
      <h2 id="actHeading">2. Tình tiết Công năng Sản phẩm (ACT_01..04)</h2>
      <span id="actCount" class="sub">Đã chọn: 0</span>
    </div>
    <div id="actGrid" class="grid"></div>

    <div class="section-head">
      <h2 id="modelHeading">3. Người mẫu Chốt cảnh (MOD_01..05 - Last Frame)</h2>
      <span id="modelCount" class="sub">Đã chọn: 0</span>
    </div>
    <div id="modelGrid" class="grid"></div>
  </div>

  <div id="panelScript" class="hidden">
    <div class="section-head">
      <div style="display:flex; gap:10px; align-items:center; flex-wrap:wrap;">
        <span>Tên sản phẩm trên Excel:</span>
        <input id="productNameInput" type="text" style="width:320px" placeholder="Ví dụ: Túi đeo chéo vải canvas cỡ lớn vừa A4" />
        <button class="btn-sec" onclick="autoSuggestScenesFromImages()">Tự gợi ý Cảnh theo Ảnh đã chọn</button>
        <span class="sub">Excel: {safe_excel}</span>
      </div>
      <span id="scriptSummary" class="sub"></span>
    </div>
    <div id="scriptList"></div>
  </div>
</main>

<script>
const ITEMS = {records_json};
const SCRIPT_DATA = {script_json};
const BANNED = {banned_json};
let soloSel = [];
let actSel = [];
let modelSel = [];

function isStoryboardMode() {{
  return document.getElementById('sheetInput').value === 'Storyboard-Auto';
}}

function switchTab(name) {{
  document.getElementById('panelImg').classList.toggle('hidden', name !== 'img');
  document.getElementById('panelScript').classList.toggle('hidden', name !== 'script');
  document.getElementById('tabBtnImg').classList.toggle('active', name === 'img');
  document.getElementById('tabBtnScript').classList.toggle('active', name === 'script');
}}

function renderImages() {{
  const sbMode = isStoryboardMode();
  const soloGrid = document.getElementById('soloGrid');
  const actGrid = document.getElementById('actGrid');
  const modelGrid = document.getElementById('modelGrid');
  soloGrid.innerHTML = '';
  actGrid.innerHTML = '';
  modelGrid.innerHTML = '';

  document.getElementById('soloHeading').textContent = sbMode
    ? '1. Nguyên liệu khóa Sản phẩm (Chọn 2 ảnh -> SOLO_01..02.png)'
    : 'Ảnh Nguyên Liệu Sản Phẩm (Chọn 3 ảnh -> 1.png, 2.png, 3.png)';
  document.getElementById('actHeading').textContent = sbMode
    ? '2. Tình tiết Công năng Đặc thù (Chọn 4 ảnh -> ACT_01..04.png)'
    : '2. Ảnh Tình tiết / Thao tác (Sẽ gộp sang Girl_xx khi xuất V2-OK/V3-Win)';
  document.getElementById('modelHeading').textContent = sbMode
    ? '3. Người mẫu Chốt cảnh (Chọn 5 ảnh -> MOD_01..05.png - Last Frame)'
    : '3. Ảnh Người Mẫu & Bối Cảnh (Last Frame -> Girl_01.png ..)';

  ITEMS.forEach((item, idx) => {{
    const soloPos = soloSel.indexOf(item.crop_rel);
    const actPos = actSel.indexOf(item.crop_rel);
    const modelPos = modelSel.indexOf(item.crop_rel);
    const card = document.createElement('div');
    let selClass = '';
    if (soloPos >= 0) selClass = ' sel-solo';
    else if (actPos >= 0) selClass = ' sel-act';
    else if (modelPos >= 0) selClass = ' sel-model';
    card.className = 'card' + selClass;

    let badgeText = item.role === 'solo' ? 'SOLO' : (item.role === 'act' ? 'ACT' : 'MOD');
    if (soloPos >= 0) badgeText = sbMode ? `SOLO_${{String(soloPos + 1).padStart(2, '0')}}` : `Ảnh #${{soloPos + 1}}`;
    if (actPos >= 0) badgeText = sbMode ? `ACT_${{String(actPos + 1).padStart(2, '0')}}` : `ACT #${{actPos + 1}}`;
    if (modelPos >= 0) badgeText = sbMode ? `MOD_${{String(modelPos + 1).padStart(2, '0')}}` : `Girl_${{String(modelPos + 1).padStart(2, '0')}}`;

    const trimPct = Math.round((item.bottom_trim_pct || 0.14) * 100);
    const zoomVal = item.max_zoom || 1.25;
    const cacheBust = item._ts ? `?t=${{item._ts}}` : '';

    card.innerHTML = `
      <div class="thumb-wrap" onclick="toggleSelect('${{item.crop_rel}}', '${{item.role}}')">
        <img src="/cropped/${{encodeURIComponent(item.crop_rel)}}${{cacheBust}}" alt="${{item.crop_rel}}" />
        <span class="badge-num">${{badgeText}}</span>
      </div>
      <div class="meta">
        <div class="fname" title="${{item.source}}">${{item.source}}</div>
        <div class="slider-row">
          <span>Cắt đáy: <b id="lbl_trim_${{idx}}">${{trimPct}}%</b></span>
          <input type="range" min="8" max="34" value="${{trimPct}}" oninput="document.getElementById('lbl_trim_${{idx}}').textContent=this.value+'%'" onchange="applyCrop(${{idx}}, this.value/100, null, null)" />
        </div>
        <div class="slider-row">
          <span>Zoom: <b id="lbl_zoom_${{idx}}">${{zoomVal}}x</b></span>
          <input type="range" min="100" max="170" step="5" value="${{Math.round(zoomVal*100)}}" oninput="document.getElementById('lbl_zoom_${{idx}}').textContent=(this.value/100).toFixed(2)+'x'" onchange="applyCrop(${{idx}}, null, this.value/100, null)" />
        </div>
        <div class="card-actions">
          <button class="mini-btn" onclick="applyCrop(${{idx}}, 0.28, 1.35, -0.2)">Cắt mạnh (28%)</button>
          <button class="mini-btn" onclick="applyCrop(${{idx}}, 0.14, 1.0, 0.0)">Mặc định</button>
          <button class="mini-btn" onclick="switchRole(${{idx}}, 'solo')">-> SOLO</button>
          <button class="mini-btn" onclick="switchRole(${{idx}}, 'act')">-> ACT</button>
          <button class="mini-btn" onclick="switchRole(${{idx}}, 'model')">-> MOD</button>
        </div>
      </div>
    `;
    if (item.role === 'solo') soloGrid.appendChild(card);
    else if (item.role === 'act') actGrid.appendChild(card);
    else modelGrid.appendChild(card);
  }});

  document.getElementById('soloCount').textContent = sbMode ? `Đã chọn: ${{soloSel.length}} / 2` : `Đã chọn: ${{soloSel.length}} / 3`;
  document.getElementById('actCount').textContent = sbMode ? `Đã chọn: ${{actSel.length}} / 4` : `Đã chọn: ${{actSel.length}}`;
  document.getElementById('modelCount').textContent = sbMode ? `Đã chọn: ${{modelSel.length}} / 5` : `Đã chọn: ${{modelSel.length}}`;
  document.getElementById('imgTabCount').textContent = `${{soloSel.length}} + ${{actSel.length}} + ${{modelSel.length}}`;
}}

function checkLineQA(text) {{
  const trimmed = (text || '').trim();
  const words = trimmed ? trimmed.split(/\\s+/).length : 0;
  const issues = [];
  if (words < 55 || words > 72) issues.push(`nên 60–68 từ (hiện ${{words}})`);
  if (/\\d/.test(trimmed)) issues.push('còn chữ số 0-9');
  if (/[*#•✅❌🔥⚡]/.test(trimmed)) issues.push('còn ký tự/emoji');
  const low = trimmed.toLowerCase();
  BANNED.forEach(b => {{ if (low.includes(b)) issues.push(`từ nhạy cảm "${{b}}"`); }});
  return {{ words, issues }};
}}

function suggestSceneForClip(imgName, clipIdx) {{
  const low = (imgName || '').toLowerCase();
  const isPart1 = (clipIdx % 2 === 0);
  if (low.includes('opening') || low.includes('pov')) {{
    return isPart1
      ? 'Giây 0-4 mở cận phom sản phẩm từ Ảnh 1-3; Giây 4-15 chuyển mượt sang góc POV đôi tay mở rộng kiểm tra bên trong (Ảnh 4) nói hào hứng.'
      : 'Giây 0-5 cận chi tiết khóa kéo/bề mặt từ Ảnh 1-3; Giây 5-15 chuyển sang góc POV đôi tay mở rộng cho xem sức chứa và công năng thật (Ảnh 4).';
  }}
  if (low.includes('adjusting') || low.includes('test') || low.includes('hand')) {{
    return isPart1
      ? 'Giây 0-4 cận chất liệu sản phẩm từ Ảnh 1-3; Giây 4-15 chuyển sang góc POV đôi tay kiểm tra dây đeo/chi tiết độ bền (Ảnh 4) giới thiệu giá.'
      : 'Giây 0-5 cận nút bấm và đường may từ Ảnh 1-3; Giây 5-15 chuyển mượt sang POV đôi tay chỉnh dây và test độ chắc chắn (Ảnh 4) rồi chỉ giỏ hàng.';
  }}
  if (low.includes('walking') || low.includes('street') || low.includes('lifestyle')) {{
    return isPart1
      ? 'Giây 0-5 lướt nhanh 2 góc nổi bật của sản phẩm từ Ảnh 1-3; Giây 5-15 cắt sang người mẫu mang/đeo sản phẩm sải bước ngoài phố (Ảnh 4) đọc deal hời.'
      : 'Giây 0-5 cận phom dáng sản phẩm từ Ảnh 1-3; Giây 5-15 chuyển sang người mẫu đeo sản phẩm đi thực tế ngoài đời (Ảnh 4), xoay nhẹ khoe dáng và chỉ giỏ hàng.';
  }}
  if (low.includes('holding') || low.includes('warehouse')) {{
    return isPart1
      ? 'Giây 0-4 mở cận sản phẩm xoay nhẹ từ Ảnh 1-3; Giây 4-15 cắt ra người mẫu giữa tổng kho đông khách (Ảnh 4) giơ sản phẩm to rõ sát camera nói trực diện.'
      : 'Giây 0-5 cận chi tiết chất liệu từ Ảnh 1-3; Giây 5-15 về người mẫu giữa tổng kho ôm sản phẩm ngang ngực (Ảnh 4), gật đầu tin cậy chỉ xuống giỏ hàng.';
  }}
  return isPart1
    ? 'Giây 0-4 mở cận sản phẩm từ Ảnh 1-3; Giây 4-15 chuyển sang người mẫu cầm nổi bật sản phẩm ngang ngực (Ảnh 4) cười rạng rỡ giới thiệu ưu đãi.'
    : 'Giây 0-5 cận chi tiết sử dụng thực tế từ Ảnh 1-3; Giây 5-15 về người mẫu cầm sản phẩm hoàn chỉnh (Ảnh 4), gật đầu chắc chắn chỉ tay góc dưới trái.';
}}

function findCropRelByName(name) {{
  if (!name) return '';
  const exact = ITEMS.find(x => x.crop_rel === name);
  if (exact) return exact.crop_rel;
  const low = name.toLowerCase();
  if (low.startsWith('solo_')) {{
    const k = parseInt(low.replace('solo_', ''), 10) - 1;
    if (!isNaN(k) && soloSel[k]) return soloSel[k];
  }}
  if (low.startsWith('act_')) {{
    const k = parseInt(low.replace('act_', ''), 10) - 1;
    if (!isNaN(k) && actSel[k]) return actSel[k];
  }}
  if (low.startsWith('mod_')) {{
    const k = parseInt(low.replace('mod_', ''), 10) - 1;
    if (!isNaN(k) && modelSel[k]) return modelSel[k];
  }}
  return '';
}}

function ensureClipImages() {{
  if (!Array.isArray(SCRIPT_DATA.clip_images)) SCRIPT_DATA.clip_images = [];
  for (let i = 0; i < 10; i++) {{
    const s1 = soloSel[0] || '';
    const s2 = soloSel[1] || soloSel[0] || '';
    const defAct = actSel.length ? actSel[Math.floor(i / 2) % actSel.length] : (modelSel[i % Math.max(1, modelSel.length)] || '');
    const defMod = modelSel.length ? modelSel[i % modelSel.length] : defAct;
    const cur = SCRIPT_DATA.clip_images[i];
    if (!Array.isArray(cur) || cur.length < 4) {{
      SCRIPT_DATA.clip_images[i] = [s1, s2, defAct, defMod];
    }} else {{
      SCRIPT_DATA.clip_images[i] = [
        findCropRelByName(cur[0]) || s1,
        findCropRelByName(cur[1]) || s2,
        findCropRelByName(cur[2]) || defAct,
        findCropRelByName(cur[3]) || defMod,
      ];
    }}
  }}
}}

function updateClipSlot(clipIdx, slotIdx, val) {{
  ensureClipImages();
  SCRIPT_DATA.clip_images[clipIdx][slotIdx] = val;
  renderScripts();
}}

function autoSuggestScenesFromImages() {{
  ensureClipImages();
  if (!SCRIPT_DATA.scene_prompts) SCRIPT_DATA.scene_prompts = new Array(10).fill('');
  const sbMode = isStoryboardMode();
  for (let i = 0; i < 10; i++) {{
    const ci = SCRIPT_DATA.clip_images[i];
    if (sbMode) {{
      const actTag = actSel.indexOf(ci[2]) >= 0 ? `ACT_${{String(actSel.indexOf(ci[2]) + 1).padStart(2, '0')}}` : (ci[2] || 'ACT');
      const modTag = modelSel.indexOf(ci[3]) >= 0 ? `MOD_${{String(modelSel.indexOf(ci[3]) + 1).padStart(2, '0')}}` : (ci[3] || 'MOD');
      SCRIPT_DATA.scene_prompts[i] =
        `- Bước 1 (Giây 0-4, dùng Ảnh 1-2): Mở cận chi tiết sản phẩm trong SOLO_01/SOLO_02 sắc nét, giữ nguyên phom và nhãn.\n` +
        `- Bước 2 (Giây 4-10, dùng Ảnh 3): Match-Cut dứt khoát sang đúng hành động thực tế trong ${{actTag}}, khớp nhịp lời thoại.\n` +
        `- Bước 3 (Giây 10-15, dùng Ảnh 4 Last Frame): Cắt mượt về người mẫu trong ${{modTag}}, gật đầu tự tin đọc trọn câu cuối.`;
    }} else {{
      SCRIPT_DATA.scene_prompts[i] = suggestSceneForClip(ci[3] || '', i);
    }}
  }}
  renderScripts();
}}

function buildClipPreviewHtml(clipIdx) {{
  const sbMode = isStoryboardMode();
  const ci = SCRIPT_DATA.clip_images[clipIdx] || [];
  if (!sbMode) {{
    const modelPool = [...actSel, ...modelSel];
    const imgRel = modelPool.length ? modelPool[clipIdx % modelPool.length] : '';
    return imgRel ? `<img class="clip-thumb" src="/cropped/${{encodeURIComponent(imgRel)}}" title="Ảnh 4 (Last Frame)" />` : '';
  }}
  const labels = ['Ảnh 1 (SOLO_01)', 'Ảnh 2 (SOLO_02)', 'Ảnh 3 (ACT)', 'Ảnh 4 (MOD - Last)'];
  const slotsHtml = ci.map((rel, sIdx) => `
    <div class="sb-slot">
      ${{rel ? `<img src="/cropped/${{encodeURIComponent(rel)}}" title="${{rel}}" />` : '<div style="aspect-ratio:9/16;background:#090b0f;border-radius:6px;width:100%;"></div>'}}
      <span>${{labels[sIdx]}}</span>
    </div>
  `).join('');

  const actOpts = actSel.map((r, k) => `<option value="${{r}}" ${{ci[2]===r?'selected':''}}>ACT_${{String(k+1).padStart(2,'0')}} (${{r.slice(0,18)}})</option>`).join('');
  const modOpts = modelSel.map((r, k) => `<option value="${{r}}" ${{ci[3]===r?'selected':''}}>MOD_${{String(k+1).padStart(2,'0')}} (${{r.slice(0,18)}})</option>`).join('');
  return `
    <div class="storyboard-strip">${{slotsHtml}}</div>
    <div class="sb-selects">
      <label>Ảnh 3 (ACT): <select onchange="updateClipSlot(${{clipIdx}}, 2, this.value)">${{actOpts}}</select></label>
      <label>Ảnh 4 (MOD): <select onchange="updateClipSlot(${{clipIdx}}, 3, this.value)">${{modOpts}}</select></label>
    </div>
  `;
}}

function renderScripts() {{
  ensureClipImages();
  document.getElementById('productNameInput').value = SCRIPT_DATA.product_name || '';
  const list = document.getElementById('scriptList');
  list.innerHTML = '';
  const lines = SCRIPT_DATA.lines || [];
  if (!SCRIPT_DATA.scene_prompts) SCRIPT_DATA.scene_prompts = new Array(10).fill('');
  const scenes = SCRIPT_DATA.scene_prompts;
  let totalIssues = 0;
  const sbMode = isStoryboardMode();

  for (let p = 0; p < 5; p++) {{
    const i1 = p * 2;
    const i2 = p * 2 + 1;
    const t1 = lines[i1] || '';
    const t2 = lines[i2] || '';
    const s1 = scenes[i1] || '';
    const s2 = scenes[i2] || '';
    const q1 = checkLineQA(t1);
    const q2 = checkLineQA(t2);
    totalIssues += q1.issues.length + q2.issues.length;

    const card = document.createElement('div');
    card.className = 'pair-card';
    card.innerHTML = `
      <div class="line-box">
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <b>Cặp ${{p+1}} — Phần 1 (${{p+1}}-1: Hook & Neo giá)</b>
          <span id="qa_${{i1}}" class="${{q1.issues.length ? 'qa-warn' : 'qa-ok'}}">${{q1.words}} từ ${{q1.issues.length ? '• ' + q1.issues.join(', ') : '• Đạt'}}</span>
        </div>
        ${{sbMode ? buildClipPreviewHtml(i1) : ''}}
        <div class="clip-row">
          ${{!sbMode ? buildClipPreviewHtml(i1) : ''}}
          <div style="flex:1; display:flex; flex-direction:column; gap:6px;">
            <div class="sub">Đạo diễn cảnh (gộp cùng Lời thoại vào cột SP):</div>
            <textarea class="scene-input" oninput="SCRIPT_DATA.scene_prompts[${{i1}}]=this.value">${{s1}}</textarea>
            <div class="sub">Lời thoại:</div>
            <textarea oninput="onEditLine(${{i1}}, this.value)">${{t1}}</textarea>
          </div>
        </div>
      </div>
      <div class="line-box">
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <b>Cặp ${{p+1}} — Phần 2 (${{p+1}}-2: Chứng minh & Chốt đơn)</b>
          <span id="qa_${{i2}}" class="${{q2.issues.length ? 'qa-warn' : 'qa-ok'}}">${{q2.words}} từ ${{q2.issues.length ? '• ' + q2.issues.join(', ') : '• Đạt'}}</span>
        </div>
        ${{sbMode ? buildClipPreviewHtml(i2) : ''}}
        <div class="clip-row">
          ${{!sbMode ? buildClipPreviewHtml(i2) : ''}}
          <div style="flex:1; display:flex; flex-direction:column; gap:6px;">
            <div class="sub">Đạo diễn cảnh (gộp cùng Lời thoại vào cột SP):</div>
            <textarea class="scene-input" oninput="SCRIPT_DATA.scene_prompts[${{i2}}]=this.value">${{s2}}</textarea>
            <div class="sub">Lời thoại:</div>
            <textarea oninput="onEditLine(${{i2}}, this.value)">${{t2}}</textarea>
          </div>
        </div>
      </div>
    `;
    list.appendChild(card);
  }}
  document.getElementById('scriptSummary').textContent = totalIssues === 0 ? 'Tất cả 10 câu thoại ĐẠT chuẩn QA ✓' : `Còn ${{totalIssues}} lưu ý cần chỉnh`;
}}

function onEditLine(idx, val) {{
  SCRIPT_DATA.lines[idx] = val;
  const q = checkLineQA(val);
  const el = document.getElementById(`qa_${{idx}}`);
  el.className = q.issues.length ? 'qa-warn' : 'qa-ok';
  el.textContent = `${{q.words}} từ ${{q.issues.length ? '• ' + q.issues.join(', ') : '• Đạt'}}`;
}}

function toggleSelect(cropRel, role) {{
  const maxSolo = isStoryboardMode() ? 2 : 3;
  if (role === 'solo') {{
    const i = soloSel.indexOf(cropRel);
    if (i >= 0) soloSel.splice(i, 1);
    else if (soloSel.length < maxSolo) soloSel.push(cropRel);
    else {{ soloSel.shift(); soloSel.push(cropRel); }}
  }} else if (role === 'act') {{
    const i = actSel.indexOf(cropRel);
    if (i >= 0) actSel.splice(i, 1);
    else actSel.push(cropRel);
  }} else {{
    const i = modelSel.indexOf(cropRel);
    if (i >= 0) modelSel.splice(i, 1);
    else modelSel.push(cropRel);
  }}
  renderScripts();
  renderImages();
}}

function switchRole(idx, newRole) {{
  const item = ITEMS[idx];
  item.role = newRole;
  soloSel = soloSel.filter(x => x !== item.crop_rel);
  actSel = actSel.filter(x => x !== item.crop_rel);
  modelSel = modelSel.filter(x => x !== item.crop_rel);
  if (newRole === 'solo') soloSel.push(item.crop_rel);
  else if (newRole === 'act') actSel.push(item.crop_rel);
  else modelSel.push(item.crop_rel);
  renderScripts();
  renderImages();
}}

function autoSelectDefault() {{
  const maxSolo = isStoryboardMode() ? 2 : 3;
  soloSel = ITEMS.filter(x => x.role === 'solo').slice(0, maxSolo).map(x => x.crop_rel);
  actSel = ITEMS.filter(x => x.role === 'act').slice(0, 4).map(x => x.crop_rel);
  modelSel = ITEMS.filter(x => x.role === 'model').slice(0, 5).map(x => x.crop_rel);
  renderScripts();
  renderImages();
}}

async function applyCrop(idx, trimVal, zoomVal, offYVal) {{
  const item = ITEMS[idx];
  const trim = trimVal !== null ? trimVal : (item.bottom_trim_pct || 0.14);
  const zoom = zoomVal !== null ? zoomVal : (item.max_zoom || 1.25);
  const offY = offYVal !== null ? offYVal : (item.offset_y || 0.0);
  const res = await fetch('/api/recrop', {{
    method: 'POST',
    headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{ raw_rel: item.raw_rel, crop_rel: item.crop_rel, bottom_trim: trim, max_zoom: zoom, offset_y: offY }})
  }});
  const data = await res.json();
  if (data.ok) {{
    Object.assign(ITEMS[idx], data.meta);
    ITEMS[idx]._ts = Date.now();
    renderImages();
  }}
}}

async function exportAll(writeExcel) {{
  const folder = document.getElementById('folderInput').value.trim();
  const baseDir = document.getElementById('targetInput').value.trim();
  const sheet = document.getElementById('sheetInput').value;
  const sbMode = sheet === 'Storyboard-Auto';
  SCRIPT_DATA.folder_number = folder;
  SCRIPT_DATA.product_name = document.getElementById('productNameInput').value.trim();

  if (sbMode) {{
    if (soloSel.length < 2) {{
      alert('Storyboard-Auto cần chọn đủ 2 ảnh SOLO (SOLO_01, SOLO_02)!');
      return;
    }}
    if (actSel.length === 0 || modelSel.length === 0) {{
      alert('Storyboard-Auto cần ít nhất 1 ảnh ACT và 1 ảnh MOD!');
      return;
    }}
  }} else {{
    if (soloSel.length !== 3) {{
      alert('Vui lòng chọn đủ 3 ảnh Nguyên Liệu (1, 2, 3) trước khi xuất!');
      return;
    }}
    if (actSel.length + modelSel.length === 0) {{
      alert('Vui lòng chọn ít nhất 1 ảnh Người Mẫu / Bối Cảnh!');
      return;
    }}
  }}

  const res = await fetch('/api/export', {{
    method: 'POST',
    headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{
      folder,
      base_dir: baseDir,
      solo: soloSel,
      acts: actSel,
      models: modelSel,
      write_excel: writeExcel,
      sheet,
      script_payload: SCRIPT_DATA,
    }})
  }});
  const data = await res.json();
  const sb = document.getElementById('statusBar');
  sb.style.display = 'block';
  if (data.ok) {{
    sb.textContent = `✓ Đã xuất ${{data.exported_count}} ảnh vào: ${{data.dest_dir}}` + (data.excel_msg ? ` | Excel (${{sheet}}): ${{data.excel_msg}}` : '');
  }} else {{
    sb.textContent = `Lỗi: ${{data.error}}`;
  }}
}}

autoSelectDefault();
renderScripts();
</script>
</body>
</html>"""


def serve_review_ui(
    input_dir: Path,
    cropped_dir: Path,
    records: list[dict[str, Any]],
    base_dir: str,
    folder: str,
    port: int,
    script_json_path: Path | None,
    excel_path: str,
    sheet_name: str,
) -> None:
    """Serve the unified Review Studio (images + script editor) on localhost."""
    script_payload = None
    if script_json_path and script_json_path.is_file():
        script_payload = json.loads(script_json_path.read_text(encoding="utf-8-sig"))

    html_text = build_picker_html(records, base_dir, folder, script_payload, excel_path, sheet_name)
    writer_script = Path(__file__).resolve().parent / "excel_v2ok_writer.py"

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send_json(self, code: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path in ("/", "/index.html"):
                body = html_text.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if parsed.path.startswith("/cropped/"):
                rel = urllib.parse.unquote(parsed.path[len("/cropped/") :])
                target = (cropped_dir / Path(rel).name).resolve()
                if not target.is_file() or target.parent != cropped_dir.resolve():
                    self.send_error(404)
                    return
                data = target.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            self.send_error(404)

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            data = json.loads(raw or "{}")
            if self.path == "/api/recrop":
                src = input_dir / Path(data["raw_rel"]).name
                dst = cropped_dir / Path(data["crop_rel"]).name
                meta = smart_crop_image(
                    src,
                    dst,
                    bottom_trim_pct=float(data.get("bottom_trim", 0.14)),
                    max_zoom=float(data.get("max_zoom", 1.25)),
                    offset_x=float(data.get("offset_x", 0.0)),
                    offset_y=float(data.get("offset_y", 0.0)),
                )
                self._send_json(200, {"ok": True, "meta": meta})
                return

            if self.path == "/api/export":
                try:
                    folder_num = str(data.get("folder", "01")).strip().zfill(2)
                    out_base = Path(str(data.get("base_dir", base_dir)).strip())
                    dest_dir = out_base / "giai nen" / folder_num
                    dest_dir.mkdir(parents=True, exist_ok=True)
                    sheet = str(data.get("sheet", sheet_name))
                    count = 0
                    rename_map: dict[str, str] = {}

                    if sheet == "Storyboard-Auto":
                        for idx, rel in enumerate(data.get("solo", []), start=1):
                            src = cropped_dir / Path(rel).name
                            out_name = f"SOLO_{idx:02d}.png"
                            if src.is_file():
                                shutil.copy2(src, dest_dir / out_name)
                                rename_map[Path(rel).name] = out_name
                                count += 1
                        for idx, rel in enumerate(data.get("acts", []), start=1):
                            src = cropped_dir / Path(rel).name
                            out_name = f"ACT_{idx:02d}.png"
                            if src.is_file():
                                shutil.copy2(src, dest_dir / out_name)
                                rename_map[Path(rel).name] = out_name
                                count += 1
                        for idx, rel in enumerate(data.get("models", []), start=1):
                            src = cropped_dir / Path(rel).name
                            out_name = f"MOD_{idx:02d}.png"
                            if src.is_file():
                                shutil.copy2(src, dest_dir / out_name)
                                rename_map[Path(rel).name] = out_name
                                count += 1
                    else:
                        for idx, rel in enumerate(data.get("solo", []), start=1):
                            src = cropped_dir / Path(rel).name
                            out_name = f"{idx}.png"
                            if src.is_file():
                                shutil.copy2(src, dest_dir / out_name)
                                rename_map[Path(rel).name] = out_name
                                count += 1
                        combined_models = list(data.get("acts", [])) + list(data.get("models", []))
                        for idx, rel in enumerate(combined_models, start=1):
                            src = cropped_dir / Path(rel).name
                            out_name = f"Girl_{idx:02d}.png"
                            if src.is_file():
                                shutil.copy2(src, dest_dir / out_name)
                                rename_map[Path(rel).name] = out_name
                                count += 1

                    excel_msg = ""
                    sp_payload = data.get("script_payload")
                    if sp_payload:
                        if isinstance(sp_payload.get("clip_images"), list):
                            mapped_clips = []
                            for row_imgs in sp_payload["clip_images"]:
                                if isinstance(row_imgs, list):
                                    mapped_clips.append([rename_map.get(Path(x).name, Path(x).name) if x else "" for x in row_imgs])
                            sp_payload["clip_images"] = mapped_clips
                        (dest_dir / "approved_storyboard.json").write_text(
                            json.dumps(sp_payload, ensure_ascii=False, indent=2), encoding="utf-8"
                        )
                    if sp_payload and script_json_path:
                        script_json_path.write_text(json.dumps(sp_payload, ensure_ascii=False, indent=2), encoding="utf-8")

                    if data.get("write_excel") and sp_payload:
                        target_json = script_json_path or (dest_dir / "approved_storyboard.json")
                        res = subprocess.run(
                            [sys.executable, str(writer_script), "--script-json", str(target_json), "--excel", excel_path, "--sheet", sheet],
                            capture_output=True,
                            text=True,
                            check=True,
                        )
                        excel_msg = res.stdout.strip().splitlines()[-1] if res.stdout.strip() else "OK"

                    self._send_json(200, {"ok": True, "exported_count": count, "dest_dir": str(dest_dir), "excel_msg": excel_msg})
                except Exception as exc:
                    self._send_json(500, {"ok": False, "error": str(exc)})
                return

            self._send_json(404, {"ok": False, "error": "Not found"})

    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", port), Handler) as httpd:
        url = f"http://127.0.0.1:{httpd.server_address[1]}/"
        print(f"PICKER_URL: {url}", flush=True)
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped review server.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Smart-crop AI images and open 1-page Review Studio (Images + Script Editor).")
    parser.add_argument("--input-dir", required=True, help="Folder containing raw images from Google Flow.")
    parser.add_argument("--cropped-dir", default="", help="Output folder for smart-cropped 9:16 PNGs.")
    parser.add_argument("--base-dir", default="", help="Channel BaseDir containing giai nen/<NN>/.")
    parser.add_argument("--folder", default="01", help="Target folder number inside giai nen/.")
    parser.add_argument("--script-json", default="", help="Optional 10-line script JSON to edit & approve alongside images.")
    parser.add_argument("--excel", default=r"D:\OneDrive\kenh tiktok\Tui xach\FORM LAM video 15s.xlsx", help="Excel workbook path.")
    parser.add_argument("--sheet", default="V2-OK", help="Target Excel sheet (default: V2-OK; experimental: V3-Win).")
    parser.add_argument("--bottom-trim", type=float, default=0.14, help="Bottom watermark trim fraction (default 0.14).")
    parser.add_argument("--max-zoom", type=float, default=1.25, help="Max auto-zoom factor (default 1.25).")
    parser.add_argument("--serve", action="store_true", help="Start local web Review Studio.")
    parser.add_argument("--port", type=int, default=8765, help="Local port for Review Studio.")
    args = parser.parse_args()

    input_dir = Path(args.input_dir).resolve()
    if not input_dir.is_dir():
        raise SystemExit(f"Input directory not found: {input_dir}")

    cropped_dir = Path(args.cropped_dir).resolve() if args.cropped_dir else (input_dir.parent / f"{input_dir.name}_SmartCropped")
    records = process_folder(input_dir, cropped_dir, bottom_trim=args.bottom_trim, max_zoom=args.max_zoom)

    script_path = Path(args.script_json).resolve() if args.script_json else None
    script_payload = json.loads(script_path.read_text(encoding="utf-8-sig")) if (script_path and script_path.is_file()) else None

    html_out = cropped_dir / "review_picker.html"
    html_out.write_text(
        build_picker_html(records, args.base_dir or str(input_dir.parent), args.folder, script_payload, args.excel, args.sheet),
        encoding="utf-8",
    )
    print(f"SMART_CROPPED: {len(records)} images -> {cropped_dir}")
    print(f"PICKER_HTML: {html_out}")

    if args.serve:
        serve_review_ui(
            input_dir,
            cropped_dir,
            records,
            args.base_dir or str(input_dir.parent),
            args.folder,
            args.port,
            script_path,
            args.excel,
            args.sheet,
        )


if __name__ == "__main__":
    main()
