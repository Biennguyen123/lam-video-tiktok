#!/usr/bin/env python3
"""
Validate 10-line V2/V3 TikTok scripts (5 pairs x 2 parts) + optional per-clip scene prompts,
pack them cleanly into each product's own column (Q, R, S...) in sheet V3-Win / V2-OK so multiple
products can be prepared ahead of time without overwriting a shared scene column.
Supports both live open Excel (via EXCEL7 COM on OneDrive) and closed workbook (via openpyxl).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import openpyxl


BANNED_PHRASES = (
    "má chúng nó",
    "đớp quá sâu",
    "100% khỏi",
    "tốt nhất thị trường",
    "duy nhất việt nam",
    "rẻ nhất sàn",
)


def qa_check_lines(lines: list[str]) -> list[str]:
    """Return list of QA warnings for spoken dialogue lines (ignoring 【CẢNH QUAY】 prefix if present)."""
    warnings: list[str] = []
    if len(lines) != 10:
        warnings.append(f"Can dung 10 cau thoai (5 cap), hien co {len(lines)} cau.")

    for idx, raw_line in enumerate(lines):
        pair = (idx // 2) + 1
        part = (idx % 2) + 1
        label = f"{pair}-{part}"
        text = raw_line.strip()
        if "【ĐỌC NGUYÊN VĂN LỜI THOẠI】" in text:
            text = text.split("【ĐỌC NGUYÊN VĂN LỜI THOẠI】", 1)[1].strip()
        words = text.split()
        if not (55 <= len(words) <= 72):
            warnings.append(f"Dong {label}: {len(words)} tu (khuyen nghi 60-68 tu, gioi han 55-72).")
        if re.search(r"\d", text):
            warnings.append(f"Dong {label}: Con chua chu so (nen viet thanh chu, vd 'nam ky', 'hai tram nghin').")
        if re.search(r"[*#•✅❌🔥⚡]", text):
            warnings.append(f"Dong {label}: Con ky tu dac biet / emoji.")
        low = text.lower()
        for bad in BANNED_PHRASES:
            if bad in low:
                warnings.append(f"Dong {label}: Chua cum tu nhay cam '{bad}'.")
    return warnings


def build_packed_lines(lines: list[str], scene_prompts: list[str]) -> list[str]:
    """Combine each clip's scene direction and spoken dialogue into a self-contained cell value."""
    packed: list[str] = []
    for i, line in enumerate(lines):
        clean_line = line.strip()
        scene = scene_prompts[i].strip() if i < len(scene_prompts) else ""
        if scene:
            packed.append(f"【CẢNH QUAY】 {scene} 【ĐỌC NGUYÊN VĂN LỜI THOẠI】 {clean_line}")
        else:
            packed.append(clean_line)
    return packed


def _is_excel_open(excel_path: Path) -> bool:
    wb_name = excel_path.name.replace("'", "''")
    cmd = [
        "powershell",
        "-NoProfile",
        "-Command",
        f"$p = Get-Process EXCEL -ErrorAction SilentlyContinue | Where-Object {{ $_.MainWindowTitle -like '*{wb_name}*' }}; if ($p) {{ 'OPEN' }} else {{ 'CLOSED' }}",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    return "OPEN" in res.stdout


def build_storyboard_master_prompt(v2_text: str) -> str:
    """Adapt V2-OK $F$2/$E$2 master prompt for Storyboard-Auto without dropping any quality/voice/Match-Cut rules."""
    text = v2_text.replace(
        "Dùng đúng 4 ảnh tham chiếu đã đính kèm (3 ảnh sản phẩm + 1 ảnh người mẫu cầm sản phẩm).",
        "Dùng đúng 4 ảnh tham chiếu đã đính kèm theo thứ tự cố định: Ảnh 1 và Ảnh 2 là ảnh sản phẩm gốc (SOLO), Ảnh 3 là ảnh tình tiết công năng thực tế (ACT), Ảnh 4 là khung kết nối người mẫu (MOD - Last Frame).",
    )
    out_lines: list[str] = []
    in_transition = False
    replaced_bullets = False
    for line in text.splitlines():
        if line.startswith("【CHUYỂN CẢNH MƯỢT MÀ"):
            in_transition = True
            out_lines.append(line)
            continue
        if in_transition and line.startswith("【"):
            in_transition = False
        if in_transition:
            if line.strip().startswith("- Giây "):
                if not replaced_bullets:
                    out_lines.append(
                        "- Thực hiện CHÍNH XÁC trình tự 3 bước bám đích danh 4 ảnh (Ảnh 1-2 -> Ảnh 3 -> Ảnh 4 Last Frame) được ghi ở mục 【CẢNH QUAY】 của từng dòng kịch bản bên dưới."
                    )
                    replaced_bullets = True
                continue
        out_lines.append(line)
    return "\n".join(out_lines)


def _write_via_excel_com(
    excel_path: Path,
    sheet_name: str,
    folder_num: str,
    product_name: str,
    packed_lines: list[str],
    sync_active: bool,
    clip_images: list[list[str]] | None = None,
) -> dict[str, Any]:
    """Write directly into the live Excel window using EXCEL7 AccessibleObjectFromWindow."""
    sb_f2 = ""
    sb_e2 = ""
    if sheet_name == "Storyboard-Auto" and excel_path.is_file():
        try:
            ro_wb = openpyxl.load_workbook(excel_path, read_only=True, data_only=False)
            if "V2-OK" in ro_wb.sheetnames:
                ro_v2 = ro_wb["V2-OK"]
                sb_f2 = build_storyboard_master_prompt(str(ro_v2["F2"].value or ""))
                sb_e2 = build_storyboard_master_prompt(str(ro_v2["E2"].value or ""))
            ro_wb.close()
        except Exception:
            pass

    payload = {
        "excel_path": str(excel_path),
        "sheet_name": sheet_name,
        "folder_num": folder_num,
        "product_name": product_name,
        "lines": packed_lines,
        "sync_active": sync_active,
        "clip_images_json": json.dumps(clip_images, ensure_ascii=False) if clip_images else "",
        "storyboard_f2": sb_f2,
        "storyboard_e2": sb_e2,
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as tf:
        json.dump(payload, tf, ensure_ascii=False)
        payload_path = tf.name

    ps_script = r'''
param([string]$PayloadJson)
$ErrorActionPreference = "Stop"
$data = Get-Content -LiteralPath $PayloadJson -Raw -Encoding UTF8 | ConvertFrom-Json

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class GrokExcelWriterBinder {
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

$wbName = Split-Path -Leaf $data.excel_path
$proc = Get-Process EXCEL -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like "*$wbName*" } | Select-Object -First 1
if (-not $proc) { throw "Excel workbook not open: $wbName" }

$win = [GrokExcelWriterBinder]::GetExcelWindow($proc.MainWindowHandle)
$xl = $win.Application
$wb = $xl.Workbooks.Item($wbName)
$ws = $null
foreach ($s in $wb.Worksheets) {
    if ($s.Name -eq $data.sheet_name) { $ws = $s; break }
}
if (-not $ws) {
    if ($data.sheet_name -eq "Storyboard-Auto") {
        $srcWs = $wb.Worksheets.Item("V2-OK")
        $srcWs.Copy([Type]::Missing, $wb.Worksheets.Item($wb.Worksheets.Count))
        $ws = $wb.Worksheets.Item($wb.Worksheets.Count)
        $ws.Name = "Storyboard-Auto"
        $ws.Range("Q2:DP14").ClearContents()
        if ($data.storyboard_f2) { $ws.Cells.Item(2, 6).Value2 = [string]$data.storyboard_f2 }
        if ($data.storyboard_e2) { $ws.Cells.Item(2, 5).Value2 = [string]$data.storyboard_e2 }
        $ws.Cells.Item(14, 1).Value2 = "clip_images (JSON)"
    } else {
        throw "Worksheet not found: $($data.sheet_name)"
    }
}

$folderKeyInt = $data.folder_num.TrimStart("0")
if (-not $folderKeyInt) { $folderKeyInt = $data.folder_num }

$targetCol = $null
for ($c = 17; $c -le 120; $c++) {
    $r2 = ([string]$ws.Cells.Item(2, $c).Text).Trim()
    if ($r2 -eq $data.folder_num -or $r2 -eq $folderKeyInt) {
        $targetCol = $c
        break
    }
}
if (-not $targetCol) {
    for ($c = 17; $c -le 120; $c++) {
        $r2 = ([string]$ws.Cells.Item(2, $c).Text).Trim()
        $r3 = ([string]$ws.Cells.Item(3, $c).Text).Trim()
        $r4 = ([string]$ws.Cells.Item(4, $c).Text).Trim()
        if (-not $r2 -and -not $r3 -and -not $r4) {
            $targetCol = $c
            break
        }
    }
}
if (-not $targetCol) { throw "No free column found between 17 and 120." }

$ws.Cells.Item(2, $targetCol).Value2 = [int]$folderKeyInt
$ws.Cells.Item(3, $targetCol).Value2 = [string]$data.product_name
for ($i = 0; $i -lt $data.lines.Count; $i++) {
    $ws.Cells.Item(4 + $i, $targetCol).Value2 = [string]$data.lines[$i]
    if ($data.sync_active) {
        $ws.Cells.Item(4 + $i, 2).Value2 = [string]$data.lines[$i]
    }
}
if ($data.clip_images_json) {
    $ws.Cells.Item(14, $targetCol).Value2 = [string]$data.clip_images_json
    if ($data.sync_active) {
        $ws.Cells.Item(14, 2).Value2 = [string]$data.clip_images_json
    }
}
$xl.Calculate()
Write-Output "WRITTEN_COM col=$targetCol folder=$folderKeyInt sheet=$($data.sheet_name)"
'''
    with tempfile.NamedTemporaryFile("w", suffix=".ps1", encoding="utf-8", delete=False) as psf:
        psf.write(ps_script)
        ps_path = psf.name

    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps_path, "-PayloadJson", payload_path],
            capture_output=True,
            text=True,
            check=True,
        )
        return {"mode": "excel_com", "stdout": res.stdout.strip()}
    finally:
        Path(payload_path).unlink(missing_ok=True)
        Path(ps_path).unlink(missing_ok=True)


def _ensure_storyboard_sheet_openpyxl(wb: openpyxl.Workbook) -> openpyxl.worksheet.worksheet.Worksheet:
    """Ensure Storyboard-Auto sheet exists, cloned cleanly from V2-OK with full rules preserved."""
    if "Storyboard-Auto" in wb.sheetnames:
        return wb["Storyboard-Auto"]
    if "V2-OK" not in wb.sheetnames:
        raise RuntimeError("Khong tim thay sheet V2-OK de nhan ban sang Storyboard-Auto.")
    ws = wb.copy_worksheet(wb["V2-OK"])
    ws.title = "Storyboard-Auto"
    ws["F2"] = build_storyboard_master_prompt(str(ws["F2"].value or ""))
    ws["E2"] = build_storyboard_master_prompt(str(ws["E2"].value or ""))
    ws["A14"] = "clip_images (JSON)"
    for c in range(17, 121):
        for r in range(2, 15):
            if ws.cell(r, c).value is not None:
                ws.cell(r, c).value = None
    return ws


def _write_via_openpyxl(
    excel_path: Path,
    sheet_name: str,
    folder_num: str,
    product_name: str,
    packed_lines: list[str],
    sync_active: bool,
    clip_images: list[list[str]] | None = None,
) -> dict[str, Any]:
    wb = openpyxl.load_workbook(excel_path)
    if sheet_name not in wb.sheetnames and sheet_name == "Storyboard-Auto":
        ws = _ensure_storyboard_sheet_openpyxl(wb)
    else:
        ws = wb[sheet_name]
    folder_int = folder_num.lstrip("0") or folder_num

    target_col = None
    for c in range(17, 121):
        r2 = str(ws.cell(2, c).value or "").strip()
        if r2 == folder_num or r2 == folder_int:
            target_col = c
            break
    if target_col is None:
        for c in range(17, 121):
            r2 = str(ws.cell(2, c).value or "").strip()
            r3 = str(ws.cell(3, c).value or "").strip()
            r4 = str(ws.cell(4, c).value or "").strip()
            if not r2 and not r3 and not r4:
                target_col = c
                break
    if target_col is None:
        raise RuntimeError("Khong tim thay cot trong tu cot Q den 120.")

    ws.cell(2, target_col, int(folder_int) if folder_int.isdigit() else folder_int)
    ws.cell(3, target_col, product_name)
    for i, text in enumerate(packed_lines):
        ws.cell(4 + i, target_col, text)
        if sync_active:
            ws.cell(4 + i, 2, text)
    if clip_images:
        cj = json.dumps(clip_images, ensure_ascii=False)
        ws.cell(14, target_col, cj)
        if sync_active:
            ws.cell(14, 2, cj)

    wb.save(excel_path)
    col_letter = openpyxl.utils.get_column_letter(target_col)
    return {"mode": "openpyxl", "col": target_col, "col_letter": col_letter, "folder": folder_int, "sheet": sheet_name}


def main() -> None:
    parser = argparse.ArgumentParser(description="QA-check and pack scenes + dialogue into product column in V3-Win / V2-OK.")
    parser.add_argument("--script-json", required=True, help="JSON file with folder_number, product_name, lines[10], optional scene_prompts[10].")
    parser.add_argument("--excel", default=r"D:\OneDrive\kenh tiktok\Tui xach\FORM LAM video 15s.xlsx", help="Excel workbook path.")
    parser.add_argument("--sheet", default="V2-OK", help="Target worksheet name (default: V2-OK; experimental: V3-Win).")
    parser.add_argument("--no-sync-active", action="store_true", help="Do not sync into Col B (active preview column).")
    parser.add_argument("--dry-run", action="store_true", help="Only run QA check without modifying Excel.")
    args = parser.parse_args()

    payload = json.loads(Path(args.script_json).read_text(encoding="utf-8-sig"))
    folder_num = str(payload["folder_number"]).strip()
    product_name = str(payload["product_name"]).strip()
    lines = [str(x).strip() for x in payload["lines"]]
    scene_prompts = [str(x).strip() for x in payload.get("scene_prompts", [])]
    clip_images = payload.get("clip_images") if isinstance(payload.get("clip_images"), list) else None

    warnings = qa_check_lines(lines)
    packed_lines = build_packed_lines(lines, scene_prompts)
    print(f"QA_CHECK: folder={folder_num} | product={product_name} | lines={len(lines)} | scenes={len(scene_prompts)} | clip_images={len(clip_images or [])} | warnings={len(warnings)}")
    for w in warnings:
        print(f"  [WARN] {w}")

    if args.dry_run:
        return

    excel_path = Path(args.excel)
    sync_active = not args.no_sync_active
    if _is_excel_open(excel_path):
        info = _write_via_excel_com(excel_path, args.sheet, folder_num, product_name, packed_lines, sync_active, clip_images)
    else:
        info = _write_via_openpyxl(excel_path, args.sheet, folder_num, product_name, packed_lines, sync_active, clip_images)
    print("RESULT:", json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()
