#!/usr/bin/env python3
"""
Smart-crop AI images (remove bottom AI watermark, frame subject/product prominently in 9:16 1080x1920)
and launch a 1-page interactive review picker to export 1..3.png + Girl_01..10.png into giai nen/<NN>/.
"""

from __future__ import annotations

import argparse
import html
import http.server
import json
import os
import re
import shutil
import socketserver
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


def classify_role(filename: str) -> str:
    """Classify an image file as 'solo' or 'model' based on Flow Win Pro / V2 / V1 naming conventions."""
    low = filename.lower()
    if "_solo_" in low or "product_solo" in low or re.match(r"^[123]\.(png|jpg|jpeg|webp)$", low):
        return "solo"
    if any(
        k in low
        for k in (
            "_model_",
            "warehouse_crowd",
            "pov_action",
            "lifestyle_action",
            "store_review",
            "factory_review",
            "free_review",
            "girl_",
            "woman_",
        )
    ):
        return "model"
    return "model"


def _compute_saliency_box(arr_rgb: np.ndarray, role: str) -> tuple[int, int, int, int]:
    """
    Estimate the salient subject/product bounding box (x1, y1, x2, y2) on a watermark-trimmed image
    using border-color contrast + local edge energy (pure NumPy, no OpenCV required).
    """
    h, w, _ = arr_rgb.shape
    # Downscale to max 240px side for fast saliency computation
    scale = min(1.0, 240.0 / max(h, w))
    sh, sw = max(32, int(round(h * scale))), max(32, int(round(w * scale)))
    small = Image.fromarray(arr_rgb).resize((sw, sh), Image.BILINEAR)
    s_arr = np.asarray(small, dtype=np.float32)

    # Edge magnitude via finite differences
    gx = np.abs(np.diff(s_arr, axis=1, prepend=s_arr[:, :1, :])).mean(axis=2)
    gy = np.abs(np.diff(s_arr, axis=0, prepend=s_arr[:1, :, :])).mean(axis=2)
    edges = np.hypot(gx, gy)

    # Color distance from outer top/left/right border median (strong for studio/solo shots)
    border_pixels = np.concatenate(
        [s_arr[: max(2, sh // 16), :, :].reshape(-1, 3),
         s_arr[:, : max(2, sw // 16), :].reshape(-1, 3),
         s_arr[:, -max(2, sw // 16) :, :].reshape(-1, 3)],
        axis=0,
    )
    bg_med = np.median(border_pixels, axis=0)
    color_dist = np.linalg.norm(s_arr - bg_med, axis=2)

    # Normalize maps and combine
    e_norm = edges / (np.percentile(edges, 98) + 1e-5)
    c_norm = color_dist / (np.percentile(color_dist, 98) + 1e-5)

    # Vertical prior: avoid overly favoring empty bottom background; preserve top head/subject
    yy = np.linspace(0.0, 1.0, sh)[:, None]
    xx = np.linspace(0.0, 1.0, sw)[None, :]
    center_x_prior = 1.0 - 0.35 * np.abs(xx - 0.5) * 2.0
    if role == "solo":
        sal = (0.55 * c_norm + 0.45 * e_norm) * center_x_prior
    else:
        top_bias = np.where(yy < 0.78, 1.0, 0.45)
        sal = (0.72 * e_norm + 0.28 * c_norm) * center_x_prior * top_bias

    # Threshold top salient pixels
    thresh = np.percentile(sal, 78 if role == "solo" else 74)
    mask = sal >= thresh
    ys, xs = np.where(mask)

    if len(xs) < 12:
        return (0, 0, w, h)

    # Trim extreme 2% noise outliers
    x1 = int(np.percentile(xs, 2) / scale)
    x2 = int(np.percentile(xs, 98) / scale)
    y1 = int(np.percentile(ys, 1 if role == "model" else 2) / scale)
    y2 = int(np.percentile(ys, 98) / scale)

    # Guard against tiny degenerate boxes
    if (x2 - x1) < w * 0.22 or (y2 - y1) < h * 0.22:
        return (0, 0, w, h)
    return (max(0, x1), max(0, y1), min(w, x2), min(h, y2))


def smart_crop_image(
    src_path: Path,
    out_path: Path,
    bottom_trim_pct: float = 0.085,
    max_zoom: float = 1.28,
    resize_to: tuple[int, int] | None = TARGET_SIZE,
) -> dict[str, Any]:
    """
    Crop bottom AI watermark, locate salient subject/product, zoom cleanly within max_zoom
    preserving 9:16 aspect ratio, and save high-res output.
    """
    role = classify_role(src_path.name)
    with Image.open(src_path) as raw_img:
        img = ImageOps.exif_transpose(raw_img).convert("RGB")
        w, h = img.size

        # 1. Remove bottom margin where AI watermark appears
        trim_px = max(0, min(int(h * 0.30), int(round(h * bottom_trim_pct))))
        clean_h = h - trim_px
        clean_img = img.crop((0, 0, w, clean_h))

        # 2. Compute salient region on watermark-free area
        arr = np.asarray(clean_img)
        sx1, sy1, sx2, sy2 = _compute_saliency_box(arr, role)

        # Add breathing padding around salient box
        pad_x = int(round((sx2 - sx1) * (0.14 if role == "solo" else 0.10)))
        pad_top = int(round((sy2 - sy1) * (0.14 if role == "solo" else 0.12)))
        pad_bot = int(round((sy2 - sy1) * (0.14 if role == "solo" else 0.10)))

        bx1 = max(0, sx1 - pad_x)
        bx2 = min(w, sx2 + pad_x)
        by1 = max(0, sy1 - pad_top)
        by2 = min(clean_h, sy2 + pad_bot)

        # 3. Fit largest/cleanest 9:16 box that respects max_zoom and contains [bx1..bx2, by1..by2]
        # Maximum 9:16 box inside (w, clean_h)
        max_crop_h = clean_h
        max_crop_w = int(round(max_crop_h * TARGET_RATIO))
        if max_crop_w > w:
            max_crop_w = w
            max_crop_h = int(round(max_crop_w / TARGET_RATIO))

        # Desired box size covering the padded salient region
        req_w = bx2 - bx1
        req_h = bx2 - bx1  # placeholder overwritten below
        req_h = by2 - by1
        if req_w / max(1, req_h) > TARGET_RATIO:
            crop_w = req_w
            crop_h = int(round(crop_w / TARGET_RATIO))
        else:
            crop_h = req_h
            crop_w = int(round(crop_h * TARGET_RATIO))

        # Respect max_zoom relative to max_crop_w/h (prevent excessive quality loss)
        min_allowed_w = int(round(max_crop_w / max(1.0, max_zoom)))
        min_allowed_h = int(round(max_crop_h / max(1.0, max_zoom)))
        crop_w = max(crop_w, min_allowed_w)
        crop_h = max(crop_h, min_allowed_h)

        # Clamp to max 9:16 bounds inside clean_img
        if crop_w > max_crop_w or crop_h > max_crop_h:
            crop_w, crop_h = max_crop_w, max_crop_h

        # Center crop window around salient center, clamped to clean_img bounds
        cx = (bx1 + bx2) // 2
        cy = (by1 + by2) // 2
        left = max(0, min(w - crop_w, cx - crop_w // 2))
        top = max(0, min(clean_h - crop_h, cy - crop_h // 2))

        # For model shots, bias slightly upward if top of salient box would clip
        if role == "model" and top > by1:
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
            "bottom_trim_pct": bottom_trim_pct,
        }


def process_folder(
    input_dir: Path,
    cropped_dir: Path,
    bottom_trim: float,
    max_zoom: float,
) -> list[dict[str, Any]]:
    """Smart-crop all supported images in input_dir and return metadata records."""
    files = sorted(
        [p for p in input_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS],
        key=lambda p: (0 if classify_role(p.name) == "solo" else 1, p.name.lower()),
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


def build_picker_html(records: list[dict[str, Any]], target_dir: str, folder_num: str) -> str:
    """Render a standalone 1-page interactive picker HTML."""
    records_json = json.dumps(records, ensure_ascii=False)
    safe_target = html.escape(target_dir)
    safe_folder = html.escape(folder_num)
    return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Duyet Anh Nhanh - Folder {safe_folder}</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background: #0f1115; color: #f1f5f9; }}
    header {{ position: sticky; top: 0; z-index: 20; background: #161922ee; backdrop-filter: blur(8px); border-bottom: 1px solid #2a3040; padding: 12px 20px; display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; }}
    .title {{ font-size: 16px; font-weight: 700; }}
    .sub {{ font-size: 12px; color: #94a3b8; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
    input[type="text"], input[type="number"] {{ background: #0b0d12; color: #fff; border: 1px solid #334155; border-radius: 8px; padding: 6px 10px; font-size: 13px; }}
    button {{ cursor: pointer; border: none; border-radius: 8px; padding: 8px 14px; font-size: 13px; font-weight: 600; transition: 0.15s; }}
    .btn-primary {{ background: #2563eb; color: #fff; }}
    .btn-primary:hover {{ background: #1d4ed8; }}
    .btn-sec {{ background: #1e293b; color: #e2e8f0; border: 1px solid #334155; }}
    .btn-sec:hover {{ background: #334155; }}
    .btn-green {{ background: #16a34a; color: #fff; }}
    .btn-green:hover {{ background: #15803d; }}
    main {{ max-width: 1480px; margin: 0 auto; padding: 18px 20px 60px; }}
    .section-head {{ display: flex; align-items: center; justify-content: space-between; margin: 18px 0 10px; padding-bottom: 6px; border-bottom: 1px solid #232836; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 14px; }}
    .card {{ background: #171b24; border: 2px solid #262d3d; border-radius: 14px; overflow: hidden; display: flex; flex-direction: column; transition: 0.15s; position: relative; }}
    .card.sel-solo {{ border-color: #f59e0b; box-shadow: 0 0 0 2px #f59e0b44; }}
    .card.sel-model {{ border-color: #3b82f6; box-shadow: 0 0 0 2px #3b82f644; }}
    .thumb-wrap {{ position: relative; aspect-ratio: 9/16; background: #090b0f; cursor: pointer; overflow: hidden; }}
    .thumb-wrap img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
    .badge-num {{ position: absolute; top: 8px; left: 8px; padding: 4px 9px; border-radius: 999px; font-size: 12px; font-weight: 700; background: #000a; color: #fff; }}
    .sel-solo .badge-num {{ background: #f59e0b; color: #111; }}
    .sel-model .badge-num {{ background: #3b82f6; color: #fff; }}
    .meta {{ padding: 8px 10px; font-size: 11px; color: #cbd5e1; display: flex; flex-direction: column; gap: 6px; }}
    .fname {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-weight: 600; color: #f8fafc; }}
    .card-actions {{ display: flex; gap: 6px; align-items: center; justify-content: space-between; }}
    .mini-btn {{ padding: 4px 7px; font-size: 11px; border-radius: 6px; background: #262d3d; color: #e2e8f0; }}
    .mini-btn:hover {{ background: #384359; }}
    #statusBar {{ font-size: 13px; padding: 8px 14px; border-radius: 8px; background: #1e293b; color: #93c5fd; display: none; margin-bottom: 12px; }}
  </style>
</head>
<body>
<header>
  <div>
    <div class="title">Duyệt Ảnh Smart-Crop (9:16 Sạch Logo)</div>
    <div class="sub">Click ảnh để đánh số chọn 3 Nguyên liệu (1,2,3) & Người mẫu (Girl_01..10)</div>
  </div>
  <div class="controls">
    <label class="sub">Folder số: <input id="folderInput" type="text" value="{safe_folder}" style="width:64px" /></label>
    <label class="sub">Thư mục giai nen: <input id="targetInput" type="text" value="{safe_target}" style="width:320px" /></label>
    <button class="btn-sec" onclick="autoSelectDefault()">Chọn nhanh (3 Solo + Tất cả Model)</button>
    <button class="btn-sec" onclick="clearAll()">Bỏ chọn hết</button>
    <button class="btn-green" onclick="exportSelected()">Xuất vào giai nen (&lt;NN&gt;)</button>
  </div>
</header>
<main>
  <div id="statusBar"></div>

  <div class="section-head">
    <h2>1. Ảnh Nguyên Liệu Sản Phẩm (Chọn đúng 3 ảnh -> 1.png, 2.png, 3.png)</h2>
    <span id="soloCount" class="sub">Đã chọn: 0 / 3</span>
  </div>
  <div id="soloGrid" class="grid"></div>

  <div class="section-head">
    <h2>2. Ảnh Người Mẫu Tương Tác (Last Frame -> Girl_01.png .. Girl_NN.png)</h2>
    <span id="modelCount" class="sub">Đã chọn: 0</span>
  </div>
  <div id="modelGrid" class="grid"></div>
</main>

<script>
const ITEMS = {records_json};
let soloSel = [];
let modelSel = [];

function render() {{
  const soloGrid = document.getElementById('soloGrid');
  const modelGrid = document.getElementById('modelGrid');
  soloGrid.innerHTML = '';
  modelGrid.innerHTML = '';

  ITEMS.forEach((item, idx) => {{
    const isSolo = item.role === 'solo';
    const soloPos = soloSel.indexOf(item.crop_rel);
    const modelPos = modelSel.indexOf(item.crop_rel);
    const card = document.createElement('div');
    card.className = 'card' + (soloPos >= 0 ? ' sel-solo' : (modelPos >= 0 ? ' sel-model' : ''));

    let badgeText = isSolo ? 'Nguyên liệu' : 'Người mẫu';
    if (soloPos >= 0) badgeText = `Ảnh #${{soloPos + 1}}`;
    if (modelPos >= 0) badgeText = `Girl_${{String(modelPos + 1).padStart(2, '0')}}`;

    const cacheBust = item._ts ? `?t=${{item._ts}}` : '';
    card.innerHTML = `
      <div class="thumb-wrap" onclick="toggleSelect('${{item.crop_rel}}', '${{item.role}}')">
        <img src="/cropped/${{encodeURIComponent(item.crop_rel)}}${{cacheBust}}" alt="${{item.crop_rel}}" />
        <span class="badge-num">${{badgeText}}</span>
      </div>
      <div class="meta">
        <div class="fname" title="${{item.source}}">${{item.source}}</div>
        <div>Zoom: ${{item.zoom}}x | Cắt đáy: ${{Math.round(item.bottom_trim_pct * 100)}}%</div>
        <div class="card-actions">
          <button class="mini-btn" onclick="recrop('${{item.raw_rel}}', '${{item.crop_rel}}', 0.12, 1.35, ${{idx}})">Zoom+ / Cắt sâu</button>
          <button class="mini-btn" onclick="recrop('${{item.raw_rel}}', '${{item.crop_rel}}', 0.08, 1.0, ${{idx}})">Nới rộng</button>
          <button class="mini-btn" onclick="switchRole(${{idx}})">Đổi nhóm</button>
        </div>
      </div>
    `;
    (isSolo ? soloGrid : modelGrid).appendChild(card);
  }});

  document.getElementById('soloCount').textContent = `Đã chọn: ${{soloSel.length}} / 3`;
  document.getElementById('modelCount').textContent = `Đã chọn: ${{modelSel.length}}`;
}}

function toggleSelect(cropRel, role) {{
  if (role === 'solo') {{
    const i = soloSel.indexOf(cropRel);
    if (i >= 0) soloSel.splice(i, 1);
    else if (soloSel.length < 3) soloSel.push(cropRel);
    else {{ soloSel.shift(); soloSel.push(cropRel); }}
  }} else {{
    const i = modelSel.indexOf(cropRel);
    if (i >= 0) modelSel.splice(i, 1);
    else modelSel.push(cropRel);
  }}
  render();
}}

function switchRole(idx) {{
  const item = ITEMS[idx];
  const old = item.role;
  item.role = old === 'solo' ? 'model' : 'solo';
  soloSel = soloSel.filter(x => x !== item.crop_rel);
  modelSel = modelSel.filter(x => x !== item.crop_rel);
  render();
}}

function autoSelectDefault() {{
  soloSel = ITEMS.filter(x => x.role === 'solo').slice(0, 3).map(x => x.crop_rel);
  modelSel = ITEMS.filter(x => x.role === 'model').map(x => x.crop_rel);
  render();
}}

function clearAll() {{
  soloSel = [];
  modelSel = [];
  render();
}}

async function recrop(rawRel, cropRel, trim, zoom, idx) {{
  const res = await fetch('/api/recrop', {{
    method: 'POST',
    headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{ raw_rel: rawRel, crop_rel: cropRel, bottom_trim: trim, max_zoom: zoom }})
  }});
  const data = await res.json();
  if (data.ok) {{
    ITEMS[idx].zoom = data.meta.zoom;
    ITEMS[idx].bottom_trim_pct = data.meta.bottom_trim_pct;
    ITEMS[idx]._ts = Date.now();
    render();
  }}
}}

async function exportSelected() {{
  const folder = document.getElementById('folderInput').value.trim();
  const baseDir = document.getElementById('targetInput').value.trim();
  if (soloSel.length !== 3) {{
    alert('Vui lòng chọn đủ 3 ảnh Nguyên Liệu (1, 2, 3) trước khi xuất!');
    return;
  }}
  if (modelSel.length === 0) {{
    alert('Vui lòng chọn ít nhất 1 ảnh Người Mẫu!');
    return;
  }}
  const res = await fetch('/api/export', {{
    method: 'POST',
    headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{ folder, base_dir: baseDir, solo: soloSel, models: modelSel }})
  }});
  const data = await res.json();
  const sb = document.getElementById('statusBar');
  sb.style.display = 'block';
  if (data.ok) {{
    sb.textContent = `Đã xuất thành công ${{data.exported_count}} ảnh vào: ${{data.dest_dir}}`;
  }} else {{
    sb.textContent = `Lỗi: ${{data.error}}`;
  }}
}}

autoSelectDefault();
</script>
</body>
</html>"""


def serve_review_ui(input_dir: Path, cropped_dir: Path, records: list[dict[str, Any]], base_dir: str, folder: str, port: int) -> None:
    """Serve the 1-page review picker locally with instant recrop & export to giai nen/<NN>/."""
    html_text = build_picker_html(records, base_dir, folder)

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
                    bottom_trim_pct=float(data.get("bottom_trim", 0.085)),
                    max_zoom=float(data.get("max_zoom", 1.28)),
                )
                self._send_json(200, {"ok": True, "meta": meta})
                return
            if self.path == "/api/export":
                folder_num = str(data.get("folder", "01")).strip().zfill(2)
                out_base = Path(str(data.get("base_dir", base_dir)).strip())
                dest_dir = out_base / "giai nen" / folder_num
                dest_dir.mkdir(parents=True, exist_ok=True)
                count = 0
                for idx, rel in enumerate(data.get("solo", []), start=1):
                    src = cropped_dir / Path(rel).name
                    if src.is_file():
                        shutil.copy2(src, dest_dir / f"{idx}.png")
                        count += 1
                for idx, rel in enumerate(data.get("models", []), start=1):
                    src = cropped_dir / Path(rel).name
                    if src.is_file():
                        shutil.copy2(src, dest_dir / f"Girl_{idx:02d}.png")
                        count += 1
                self._send_json(200, {"ok": True, "exported_count": count, "dest_dir": str(dest_dir)})
                return
            self._send_json(404, {"ok": False, "error": "Not found"})

    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", port), Handler) as httpd:
        url = f"http://127.0.0.1:{httpd.server_address[1]}/"
        print(f"PICKER_URL: {url}")
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped review server.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Smart-crop AI images and open 1-page review picker.")
    parser.add_argument("--input-dir", required=True, help="Folder containing raw images from Google Flow.")
    parser.add_argument("--cropped-dir", default="", help="Output folder for smart-cropped 9:16 PNGs.")
    parser.add_argument("--base-dir", default="", help="Channel BaseDir containing giai nen/<NN>/.")
    parser.add_argument("--folder", default="01", help="Target folder number inside giai nen/.")
    parser.add_argument("--bottom-trim", type=float, default=0.085, help="Bottom watermark trim fraction (default 0.085).")
    parser.add_argument("--max-zoom", type=float, default=1.28, help="Max auto-zoom factor to highlight subject (default 1.28).")
    parser.add_argument("--serve", action="store_true", help="Start local web picker UI after smart-crop.")
    parser.add_argument("--port", type=int, default=8765, help="Local port for review picker UI.")
    args = parser.parse_args()

    input_dir = Path(args.input_dir).resolve()
    if not input_dir.is_dir():
        raise SystemExit(f"Input directory not found: {input_dir}")

    cropped_dir = Path(args.cropped_dir).resolve() if args.cropped_dir else (input_dir.parent / f"{input_dir.name}_SmartCropped")
    records = process_folder(input_dir, cropped_dir, bottom_trim=args.bottom_trim, max_zoom=args.max_zoom)

    html_out = cropped_dir / "review_picker.html"
    html_out.write_text(build_picker_html(records, args.base_dir or str(input_dir.parent), args.folder), encoding="utf-8")
    print(f"SMART_CROPPED: {len(records)} images -> {cropped_dir}")
    print(f"PICKER_HTML: {html_out}")

    if args.serve:
        serve_review_ui(input_dir, cropped_dir, records, args.base_dir or str(input_dir.parent), args.folder, args.port)


if __name__ == "__main__":
    main()
