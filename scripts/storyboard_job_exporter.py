#!/usr/bin/env python3
"""
Independent job exporter for Storyboard-Auto (keeps video-bot-tele/scripts/export_excel_jobs.ps1 untouched).
Reads an approved Storyboard-Auto JSON (or Excel sheet 'Storyboard-Auto'), validates per-clip 4-image sets
[SOLO_01, SOLO_02, ACT_k, MOD_m] on disk, computes non-overlapping output names starting at max_pair + 1,
and emits a @GrokKian_bot-compatible jobs JSON array.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import openpyxl

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import excel_v2ok_writer as writer_mod  # noqa: E402


FALLBACK_PART1_MASTER = """Tạo video review sản phẩm (PHẦN 1 — HOOK & BIẾN HÓA SẢN PHẨM)

【ĐỊNH DẠNG VIDEO — BẮT BUỘC】
- Tỉ lệ khung hình 9:16, độ phân giải 1080x1920, 30fps, lấp đầy toàn khung hình, không viền đen, không crop mất sản phẩm.
- Sản phẩm và khuôn mặt luôn nằm trong vùng an toàn: ở giữa khung, cách xa mép dưới (35% phía dưới) và mép phải.
- Màu sắc chân thật như quay bằng điện thoại cao cấp, ánh sáng đồng nhất giữa các cảnh, chuyển động tự nhiên, không bị nhựa giống AI.
- Tuyệt đối không chèn chữ, phụ đề, không để lại watermark hay logo góc màn hình.

【GIỌNG NÓI CỐ ĐỊNH — BẮT BUỘC, GIỮ ĐỒNG NHẤT TUYỆT ĐỐI】
- Một giọng nữ duy nhất, tiếng Việt giọng chuẩn, 25-30 tuổi, âm sắc ấm, rõ, nhịp nói vừa-nhanh, dứt khoát và hào hứng như đang trò chuyện với khách.
- Giọng thu sạch như micro cài áo, không vang vọng, không nhạc nền, không tạp âm.

【NGUỒN HÌNH ẢNH】
Dùng đúng 4 ảnh tham chiếu đã đính kèm theo thứ tự cố định: Ảnh 1 và Ảnh 2 là ảnh sản phẩm gốc (SOLO), Ảnh 3 là ảnh tình tiết công năng thực tế (ACT), Ảnh 4 là khung kết nối người mẫu (MOD - Last Frame).

【QUY TẮC GIỮ NGUYÊN SẢN PHẨM — BẮT BUỘC】
- Chỉ dùng đúng sản phẩm trong ảnh, giữ nguyên 100% màu sắc, hình dáng, chất liệu, chi tiết và vị trí logo/chữ trên bao bì.
- Không biến dạng sản phẩm khi chuyển cảnh, không thêm đồ vật lạ.

【CHUYỂN CẢNH MƯỢT MÀ & NHỊP CẮT DỨT KHOÁT (MATCH-CUT / HARD-CUT)】
- Giữa các cảnh dùng CẮT DỨT KHOÁT theo đúng nhịp động tác (Match-Cut / Hard-Cut 2-3 giây/cảnh), đồng nhất ánh sáng, KHÔNG mờ dần (no cross-dissolve) và KHÔNG giật khựng.
- Thực hiện CHÍNH XÁC trình tự 3 bước bám đích danh 4 ảnh (Ảnh 1-2 -> Ảnh 3 -> Ảnh 4 Last Frame) được ghi ở mục 【CẢNH QUAY】 của từng dòng kịch bản bên dưới.

【CÂN ĐỐI THỜI LƯỢNG & LỜI THOẠI — ĐỌC NGUYÊN VĂN】
- Đọc TRỌN VẸN và CHÍNH XÁC toàn bộ lời thoại dưới đây bằng đúng giọng đã mô tả, không cắt, không thêm, không đổi từ. Nói xong câu cuối thì video kết thúc tự nhiên"""

FALLBACK_PART2_MASTER = """Tạo video review sản phẩm (PHẦN 2 — CHỨNG MINH CÔNG DỤNG & CHỐT ĐƠN)

【ĐỊNH DẠNG VIDEO — BẮT BUỘC】
- Tỉ lệ khung hình 9:16, độ phân giải 1080x1920, 30fps, lấp đầy toàn khung hình, không viền đen, không crop mất sản phẩm.
- Sản phẩm và khuôn mặt luôn nằm trong vùng an toàn: ở giữa khung, cách xa mép dưới (35% phía dưới) và mép phải.
- Màu sắc chân thật như quay bằng điện thoại cao cấp, ánh sáng đồng nhất giữa các cảnh, chuyển động tự nhiên, không bị nhựa giống AI.
- Tuyệt đối không chèn chữ, phụ đề, không để lại watermark hay logo góc màn hình.

【GIỌNG NÓI CỐ ĐỊNH — BẮT BUỘC, GIỮ ĐỒNG NHẤT TUYỆT ĐỐI】
- Một giọng nữ duy nhất, tiếng Việt giọng chuẩn, 25-30 tuổi, âm sắc ấm, rõ, nhịp nói vừa-nhanh, dứt khoát và đáng tin cậy.
- Giọng thu sạch như micro cài áo, không vang vọng, không nhạc nền, không tạp âm.

【NGUỒN HÌNH ẢNH】
Dùng đúng 4 ảnh tham chiếu đã đính kèm theo thứ tự cố định: Ảnh 1 và Ảnh 2 là ảnh sản phẩm gốc (SOLO), Ảnh 3 là ảnh tình tiết công năng thực tế (ACT), Ảnh 4 là khung kết nối người mẫu (MOD - Last Frame).

【QUY TẮC GIỮ NGUYÊN SẢN PHẨM — BẮT BUỘC】
- Chỉ dùng đúng sản phẩm trong ảnh, giữ nguyên 100% màu sắc, hình dáng, chất liệu, chi tiết và vị trí logo/chữ trên bao bì.
- Không biến dạng sản phẩm khi chuyển cảnh, không thêm đồ vật lạ.

【CHUYỂN CẢNH MƯỢT MÀ & ĐÁNH THẲNG CÔNG DỤNG (MATCH-CUT / HARD-CUT)】
- Giữa các cảnh dùng CẮT DỨT KHOÁT theo đúng nhịp động tác (Match-Cut / Hard-Cut 2.5-3 giây/cảnh), KHÔNG mờ dần (no cross-dissolve) và KHÔNG giật khựng.
- Thực hiện CHÍNH XÁC trình tự 3 bước bám đích danh 4 ảnh (Ảnh 1-2 -> Ảnh 3 -> Ảnh 4 Last Frame) được ghi ở mục 【CẢNH QUAY】 của từng dòng kịch bản bên dưới.

【CÂN ĐỐI THỜI LƯỢNG & LỜI THOẠI — ĐỌC NGUYÊN VĂN】
- Đọc TRỌN VẸN và CHÍNH XÁC toàn bộ lời thoại dưới đây bằng đúng giọng đã mô tả, không cắt, không thêm, không đổi từ. Nói xong câu cuối thì video kết thúc tự nhiên"""


def _read_excel_masters(excel_path: Path, sheet_name: str) -> tuple[str, str]:
    """Read $F$2 (Part 1) and $E$2 (Part 2) from Excel, adapting V2-OK if needed."""
    if excel_path.is_file():
        wb = openpyxl.load_workbook(excel_path, read_only=True, data_only=False)
        try:
            if sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                f2 = writer_mod.build_storyboard_master_prompt(str(ws["F2"].value or ""))
                e2 = writer_mod.build_storyboard_master_prompt(str(ws["E2"].value or ""))
                if f2 and e2:
                    return f2.rstrip(":"), e2.rstrip(":")
            if "V2-OK" in wb.sheetnames:
                ws = wb["V2-OK"]
                f2 = writer_mod.build_storyboard_master_prompt(str(ws["F2"].value or ""))
                e2 = writer_mod.build_storyboard_master_prompt(str(ws["E2"].value or ""))
                if f2 and e2:
                    return f2.rstrip(":"), e2.rstrip(":")
        finally:
            wb.close()
    return FALLBACK_PART1_MASTER, FALLBACK_PART2_MASTER


def _read_folder_from_excel(excel_path: Path, sheet_name: str, folder_num: str) -> dict[str, Any]:
    """Read one product's 10 packed lines and clip_images metadata from Excel (COM if open, else openpyxl)."""
    folder_int = folder_num.lstrip("0") or folder_num
    if writer_mod._is_excel_open(excel_path):
        ps_script = r'''
param([string]$ExcelPath, [string]$SheetName, [string]$FolderRaw, [string]$FolderInt)
$ErrorActionPreference = "Stop"
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class GrokExcelReaderBinder {
    [DllImport("user32.dll", SetLastError = true)]
    public static extern IntPtr FindWindowEx(IntPtr hwndParent, IntPtr hwndChildAfter, string lpszClass, string lpszWindow);
    [DllImport("oleacc.dll")]
    public static extern int AccessibleObjectFromWindow(IntPtr hwnd, uint id, ref Guid iid, [MarshalAs(UnmanagedType.IDispatch)] out object ppvObject);
    public static object GetExcelWindow(IntPtr mainHwnd) {
        IntPtr desk = FindWindowEx(mainHwnd, IntPtr.Zero, "XLDESK", null);
        IntPtr excel7 = FindWindowEx(desk, IntPtr.Zero, "EXCEL7", null);
        Guid iid = new Guid("00020400-0000-0000-C000-000000000046");
        object obj = null;
        AccessibleObjectFromWindow(excel7, 0xFFFFFFF0, ref iid, out obj);
        return obj;
    }
}
"@
$wbName = Split-Path -Leaf $ExcelPath
$proc = Get-Process EXCEL -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like "*$wbName*" } | Select-Object -First 1
$win = [GrokExcelReaderBinder]::GetExcelWindow($proc.MainWindowHandle)
$wb = $win.Application.Workbooks.Item($wbName)
$ws = $wb.Worksheets.Item($SheetName)
$targetCol = $null
for ($c = 17; $c -le 120; $c++) {
    $r2 = ([string]$ws.Cells.Item(2, $c).Text).Trim()
    if ($r2 -eq $FolderRaw -or $r2 -eq $FolderInt) { $targetCol = $c; break }
}
if (-not $targetCol) { throw "Folder $FolderRaw not found in sheet $SheetName" }
$lines = @()
for ($r = 4; $r -le 13; $r++) { $lines += ([string]$ws.Cells.Item($r, $targetCol).Value2) }
$out = @{
    folder_number = $FolderRaw
    product_name = ([string]$ws.Cells.Item(3, $targetCol).Text).Trim()
    packed_lines = $lines
    clip_images_raw = ([string]$ws.Cells.Item(14, $targetCol).Value2)
}
$out | ConvertTo-Json -Depth 5
'''
        with tempfile.NamedTemporaryFile("w", suffix=".ps1", encoding="utf-8", delete=False) as tf:
            tf.write(ps_script)
            ps_path = tf.name
        try:
            res = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    ps_path,
                    "-ExcelPath",
                    str(excel_path),
                    "-SheetName",
                    sheet_name,
                    "-FolderRaw",
                    folder_num,
                    "-FolderInt",
                    folder_int,
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            data = json.loads(res.stdout)
            clip_imgs = json.loads(data["clip_images_raw"]) if data.get("clip_images_raw") else []
            return {
                "folder_number": folder_num,
                "product_name": data["product_name"],
                "packed_lines": data["packed_lines"],
                "clip_images": clip_imgs,
            }
        finally:
            Path(ps_path).unlink(missing_ok=True)

    wb = openpyxl.load_workbook(excel_path, read_only=True, data_only=True)
    try:
        if sheet_name not in wb.sheetnames:
            raise SystemExit(f"Khong tim thay sheet '{sheet_name}' trong {excel_path}")
        ws = wb[sheet_name]
        target_col = None
        for c in range(17, 121):
            r2 = str(ws.cell(2, c).value or "").strip()
            if r2 == folder_num or r2 == folder_int:
                target_col = c
                break
        if target_col is None:
            raise SystemExit(f"Khong tim thay folder '{folder_num}' trong sheet '{sheet_name}'")
        packed = [str(ws.cell(r, target_col).value or "").strip() for r in range(4, 14)]
        c_raw = str(ws.cell(14, target_col).value or "").strip()
        return {
            "folder_number": folder_num,
            "product_name": str(ws.cell(3, target_col).value or "").strip(),
            "packed_lines": packed,
            "clip_images": json.loads(c_raw) if c_raw else [],
        }
    finally:
        wb.close()


def _resolve_folder_image_dir(base_dir: Path, folder_num: str) -> Path:
    stripped = folder_num.lstrip("0") or folder_num
    padded = folder_num.zfill(2) if folder_num.isdigit() else folder_num
    for candidate_name in dict.fromkeys([folder_num, padded, stripped]):
        cand = base_dir / "giai nen" / candidate_name
        if cand.is_dir():
            return cand
    raise SystemExit(f"Khong tim thay thu muc anh giai nen/<NN> cho folder '{folder_num}' trong {base_dir}")


def _compute_next_pair(video_dir: Path) -> int:
    if not video_dir.is_dir():
        return 1
    max_pair = 0
    for p in video_dir.iterdir():
        if p.is_file() and p.suffix.lower() == ".mp4":
            m = re.match(r"^(\d+)-(\d+)$", p.stem)
            if m:
                max_pair = max(max_pair, int(m.group(1)))
    return max_pair + 1


def build_jobs(
    base_dir: Path,
    folder_num: str,
    product_name: str,
    packed_lines: list[str],
    clip_images: list[list[str]],
    part1_master: str,
    part2_master: str,
    max_pairs: int = 5,
    create_video_dir: bool = True,
) -> list[dict[str, Any]]:
    """Validate all 4-image sets and build non-overlapping @GrokKian_bot jobs."""
    if len(packed_lines) != 10:
        raise SystemExit(f"Can dung 10 dong kich ban, hien co {len(packed_lines)}.")
    if len(clip_images) != 10:
        raise SystemExit(f"Can dung 10 bo clip_images (4 anh/clip), hien co {len(clip_images)}.")

    img_dir = _resolve_folder_image_dir(base_dir, folder_num)
    video_dir = base_dir / "video"
    if create_video_dir:
        video_dir.mkdir(parents=True, exist_ok=True)
    start_pair = _compute_next_pair(video_dir)

    limit_clips = min(10, max(1, max_pairs) * 2)
    jobs: list[dict[str, Any]] = []
    for i in range(limit_clips):
        row_imgs = clip_images[i]
        if not isinstance(row_imgs, list) or len(row_imgs) != 4:
            raise SystemExit(f"Clip {i + 1}: phai co dung 4 ten file anh [SOLO_01, SOLO_02, ACT_k, MOD_m].")

        resolved_imgs: list[str] = []
        for fname in row_imgs:
            p = img_dir / Path(str(fname).strip()).name
            if not p.is_file():
                raise SystemExit(f"Thieu file anh cho clip {i + 1}: {p}")
            resolved_imgs.append(str(p))

        excel_pair = (i // 2) + 1
        part = (i % 2) + 1
        out_pair = start_pair + (i // 2)
        output_name = f"{out_pair}-{part}.mp4"
        master = part1_master if part == 1 else part2_master
        final_prompt = f"{master}: {packed_lines[i]}"

        jobs.append(
            {
                "index": i + 1,
                "folder": folder_num,
                "product": product_name,
                "row": 4 + i,
                "excel_label": f"{excel_pair}-{part}",
                "pair": out_pair,
                "part": part,
                "output_name": output_name,
                "output_path": str(video_dir / output_name),
                "images": resolved_imgs,
                "extra_image_name": Path(resolved_imgs[3]).name,
                "act_image_name": Path(resolved_imgs[2]).name,
                "script": final_prompt,
            }
        )
    return jobs


def main() -> None:
    parser = argparse.ArgumentParser(description="Export @GrokKian_bot jobs JSON for Storyboard-Auto without touching V2-OK scripts.")
    parser.add_argument("--script-json", default="", help="Optional approved Storyboard-Auto JSON path.")
    parser.add_argument("--excel", default=r"D:\OneDrive\kenh tiktok\Tui xach\FORM LAM video 15s.xlsx", help="Excel workbook path.")
    parser.add_argument("--sheet", default="Storyboard-Auto", help="Worksheet name (default: Storyboard-Auto).")
    parser.add_argument("--folder", default="", help="Folder number inside giai nen/ (required if --script-json omitted).")
    parser.add_argument("--base-dir", required=True, help="Channel BaseDir containing giai nen/ and video/.")
    parser.add_argument("--out", default="", help="Output jobs JSON path.")
    parser.add_argument("--max-pairs", type=int, default=5, help="Max pairs to export (default: 5; use 1 for A/B test).")
    parser.add_argument("--dry-run", action="store_true", help="Validate without creating video/ or writing output file.")
    args = parser.parse_args()

    excel_path = Path(args.excel)
    base_dir = Path(args.base_dir).resolve()
    part1_master, part2_master = _read_excel_masters(excel_path, args.sheet)

    if args.script_json:
        sp = json.loads(Path(args.script_json).read_text(encoding="utf-8-sig"))
        folder_num = args.folder.strip() or str(sp["folder_number"]).strip()
        product_name = str(sp.get("product_name", "")).strip()
        lines = [str(x).strip() for x in sp["lines"]]
        scenes = [str(x).strip() for x in sp.get("scene_prompts", [])]
        packed_lines = writer_mod.build_packed_lines(lines, scenes)
        clip_images = sp.get("clip_images", [])
    else:
        if not args.folder.strip():
            raise SystemExit("Can truyen --script-json hoac --folder.")
        folder_num = args.folder.strip()
        rec = _read_folder_from_excel(excel_path, args.sheet, folder_num)
        product_name = rec["product_name"]
        packed_lines = rec["packed_lines"]
        clip_images = rec["clip_images"]

    jobs = build_jobs(
        base_dir=base_dir,
        folder_num=folder_num,
        product_name=product_name,
        packed_lines=packed_lines,
        clip_images=clip_images,
        part1_master=part1_master,
        part2_master=part2_master,
        max_pairs=args.max_pairs,
        create_video_dir=not args.dry_run,
    )

    out_path = Path(args.out).resolve() if args.out else (base_dir / f"folder{folder_num.zfill(2)}_storyboard_jobs.json")
    if not args.dry_run:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(jobs, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"STORYBOARD_JOBS: {len(jobs)} clips | start_pair={jobs[0]['pair']} | out={out_path}")
    for j in jobs:
        imgs_short = [Path(x).name for x in j["images"]]
        print(f"  [{j['output_name']} <- {j['excel_label']}] {imgs_short} | chars={len(j['script'])}")


if __name__ == "__main__":
    main()
