---
name: lam-video-tiktok
description: >-
  Bo skill 5 chang tu dong hoa lam video TikTok Affiliate cho 2 nganh Gia dung
  doi song va Tui xach: (1) Loc san pham/video win Kalodata Free 7 ngay, (2) Tao
  anh AI Google Flow khunghinh_storyboard_v4 / khunghinh_win_pro, (3) Smart-crop
  9:16 bo logo AI + trang duyet anh 3 nhom SOLO/ACT/MOD, (4) Viet kich ban 15s
  V2-OK / Storyboard-Auto ghi Excel, (5) Day Bot Tele @GrokKian_bot va ghep cap
  video thanh pham. Dung khi nguoi dung hoi tim san pham/video win Kalodata,
  tao/cat/duyet anh Flow, viet kich ban V2-OK / Storyboard-Auto / V3-Win, hoac
  chay tron quy trinh lam video TikTok.
---

# Quy trình 5 Chặng Làm Video TikTok (`lam-video-tiktok` — Bản Kalodata Win V3)

Thư mục skill tự chứa: `C:\Users\Admin\.gemini\config\skills\lam-video-tiktok\` (xem [README.md](./README.md) để xem bảng danh sách các skill nhỏ và hướng dẫn nhanh).

Cấu hình 2 kênh mặc định (`gia_dung` & `tui_xach`): [config/channels.json](./config/channels.json).

---

## Skill nhỏ 1: Săn Sản Phẩm & Học Mẫu Video AI Win trên Kalodata (Free 7 ngày)
- Đọc [docs/kalodata_win_guide.md](./docs/kalodata_win_guide.md).
- Nếu chưa đăng nhập Kalodata trên trình duyệt, nhắc người dùng đăng nhập bằng tài khoản Free 7 ngày hiện tại (hoặc nhận ảnh chụp danh sách).
- Áp bộ lọc ngành (`Gia dụng đời sống` / `Túi xách`) ít tốn lượt xem chi tiết, chấm điểm 100đ (`Win + Dễ tạo ảnh Google Flow`), xuất Top 5–10 ứng viên để người dùng duyệt.
- Khi cần phân tích đối thủ: vào `kalodata.com/video`, lọc `Last 7 Days` + `Is AI video: Yes`, tải `.mp4` các mẫu doanh thu cao để bóc tách nhịp cảnh và lời thoại.

## Skill nhỏ 2: Tạo Ảnh AI Google Flow (`khunghinh_storyboard_v4` & `khunghinh_win_pro`)
- **Playbook bắt buộc khi chạy Google Flow → Grok Telegram:** Đọc [docs/google_flow_to_grok_playbook.md](./docs/google_flow_to_grok_playbook.md) (khóa 1 khung đơn `NO collage / split-screen`, nhịp nghỉ chống bot `15–25s` giữa prompt / `45–60s` giữa sản phẩm / tối đa `3 sản phẩm/lô`, và cắt 14% đáy bỏ ngôi sao Flow về `1080×1920` trước khi nạp `@GrokKian_bot`).
- **URL Flow Tool `khunghinh_storyboard_v4` (Kiểm soát tình tiết 3 nhóm SOLO/ACT/MOD):** `https://flow.google.com/project/85aa327f-160d-46ee-828f-ad737f87b66c/tool/97a1cd23-e414-4908-af48-a6ec797dbe6d`
- **URL Flow Tool `khunghinh_win_pro` (Bản V3-Win):** `https://flow.google.com/project/85aa327f-160d-46ee-828f-ad737f87b66c/tool/e078d649-8011-4e13-8d06-0d6850c62c2d`
- *(Giữ nguyên 2 bản backup ổn định: `khunghinhchuan` `46813d48-...` và `khunghinhchuan V2` `117374a6-...`.)*
- Trên **`khunghinh_storyboard_v4`**: chọn ngành (`Gia dụng đời sống` hoặc `Túi xách / Thời trang`), thả ảnh Người mẫu + Sản phẩm, AI tự phân tích công năng sản phẩm sinh ra bộ **11 ảnh (`storyboard_11`)**:
  - `2 SOLO` (`product_solo`): 2 góc ảnh gốc khóa sản phẩm.
  - `4 ACT` (`action_proof`): 4 tình tiết thao tác/công năng đặc thù của chính sản phẩm đó (cho xem/sửa nhanh trước khi tạo).
  - `5 MOD` (`model_frame`): 5 khung người mẫu cầm sản phẩm (`Last Frame`).

## Skill nhỏ 3: Smart-Crop Bỏ Watermark AI & Trang Duyệt Nhanh 1 Trang
- Chạy script cục bộ ngay trong thư mục skill (tự nhận diện cả `_SOLO_`, `warehouse_crowd`, `pov_action`, `lifestyle_action`):
  ```powershell
  python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\smart_crop_and_review.py" `
    --input-dir "<FLOW_DOWNLOAD_DIR>" `
    --base-dir "<CHANNEL_BASE_DIR>" `
    --folder "<NN>" `
    --serve
  ```
- Người dùng xem lưới ảnh trên trình duyệt, chỉnh zoom/cắt sâu nếu cần, chọn 3 ảnh Nguyên liệu (`1.png`, `2.png`, `3.png`) + các ảnh tương tác (`Girl_01.png`..) và bấm **Xuất vào giai nen (<NN>)**.

## Skill nhỏ 4: Tạo Thoại Bằng Gemini (Tiết kiệm Token) & Ghi Excel
- **Ưu tiên tiết kiệm token:** Thay vì tự đọc ảnh và viết thoại trên Antigravity, gọi `scripts/gemini_script_gen.py` (hoặc dùng skill `tao-thoai-gemini`) để Gemini API đọc ảnh và xuất JSON chuẩn QA (`warnings=0`). Nếu dùng Gemini Web miễn phí, xem [docs/gemini_gem_instruction.md](./docs/gemini_gem_instruction.md).
- Đọc [docs/script_storyboard_auto.md](./docs/script_storyboard_auto.md) (luồng kiểm soát 100% tình tiết 4 ảnh `Storyboard-Auto`), [docs/script_v2_standard.md](./docs/script_v2_standard.md) (luồng sản xuất ổn định `V2-OK`), hoặc [docs/script_v3_win_standard.md](./docs/script_v3_win_standard.md).
- Hỗ trợ `--mode Storyboard-Auto`: đọc chính bộ ảnh `SOLO`/`ACT`/`MOD` đã cắt duyệt để tự lắp `clip_images[10]`, viết 10 `scene_prompts` 3 bước (`Ảnh 1-2 -> Ảnh 3 -> Ảnh 4 Last Frame`), và viết 10 câu thoại khớp cảnh (`warnings=0`).
- `excel_v2ok_writer.py` tự kiểm tra QA lời thoại, clone toàn bộ khung luật chất lượng `V2-OK` khi ghi sang `Storyboard-Auto` (lưu kèm `clip_images` ở hàng 14), và hỗ trợ cả Excel đang mở (`EXCEL7` COM) lẫn đóng file:
  ```powershell
  python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\excel_v2ok_writer.py" `
    --script-json ".\scripts_folder<NN>.json" `
    --sheet "V2-OK"
  ```

## Skill nhỏ 5: Đẩy Bot Tele (`@GrokKian_bot`) & Tự Động Ghép Cặp Thành Phẩm
- Luồng **`V2-OK`** ổn định: dùng `video-bot-tele/scripts/export_excel_jobs.ps1`.
- Luồng **`Storyboard-Auto`** (tách biệt hoàn toàn, giữ nguyên `export_excel_jobs.ps1`): xuất job JSON có đúng 4 ảnh riêng `[SOLO_01, SOLO_02, ACT_k, MOD_m]` cho từng clip và chống đè bằng `max_pair + 1`:
  ```powershell
  python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\storyboard_job_exporter.py" `
    --script-json ".\scripts_storyboard_<NN>.json" `
    --base-dir "<CHANNEL_BASE_DIR>" `
    --folder "<NN>" `
    --max-pairs 1
  ```
- Sau khi có báo cáo kiểm cặp, tự động ghép các cặp hợp lệ `X-1.mp4 + X-2.mp4` vào `<video_dir>\THANH_PHAM\` (bỏ qua cặp thiếu; thêm `--add-badge` nếu muốn gắn nhãn `"Giá có thể thay đổi khi hết khuyến mãi"` ở góc dưới phải vùng an toàn):
  ```powershell
  python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\auto_merge_pairs.py" `
    --video-dir "<CHANNEL_BASE_DIR>\video" `
    --results ".\folder<NN>_results.json" `
    --folder "<NN>" `
    --product "<PRODUCT_NAME>"
  ```
