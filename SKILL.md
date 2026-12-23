---
name: lam-video-tiktok
description: >-
  Bo skill 5 chang tu dong hoa lam video TikTok Affiliate cho 2 nganh Gia dung
  doi song va Tui xach: (1) Loc san pham/video win Kalodata Free 7 ngay, (2) Tao
  anh AI Google Flow khunghinh_win_pro (chuan cau truc Kalodata), (3) Smart-crop
  9:16 bo logo AI + trang duyet anh 1-click, (4) Viet kich ban 15s V3-Win ghi
  Excel, (5) Day Bot Tele @GrokKian_bot va ghep cap video thanh pham. Dung khi
  nguoi dung hoi tim san pham/video win Kalodata, tao/cat/duyet anh Flow, viet
  kich ban V3-Win / V2-OK, hoac chay tron quy trinh lam video TikTok.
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

## Skill nhỏ 2: Tạo Ảnh AI Google Flow (`khunghinh_win_pro`)
- **URL Flow Tool V3 Win (`khunghinh_win_pro`):** `https://flow.google.com/project/85aa327f-160d-46ee-828f-ad737f87b66c/tool/e078d649-8011-4e13-8d06-0d6850c62c2d`
- *(Giữ nguyên 2 bản backup cũ: `khunghinhchuan` `46813d48-...` và `khunghinhchuan V2` `117374a6-...`.)*
- Trên `khunghinh_win_pro`: chọn đúng ngành (`Gia dụng đời sống` hoặc `Túi xách / Thời trang`), thả ảnh Người mẫu + Sản phẩm, bấm/kiểm tra **`AI Tự điền từ ảnh sản phẩm`**, chọn **`Bot Tele Nhỏ (3 Solo + 6 Người)`** hoặc **`Bot Tele Full (3 Solo + 10 Người)`** để sinh đủ 4 loại khung hình win:
  - `warehouse_crowd` (Tổng kho / Đông khách — giữ chân 0–4s)
  - `pov_action` (POV đôi tay test công năng / mở ngăn túi)
  - `lifestyle_action` (Đeo thực tế / Thành quả After)
  - `product_solo` (3 ảnh nguyên liệu sạch `1, 2, 3`)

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
- Đọc [docs/script_v3_win_standard.md](./docs/script_v3_win_standard.md) (hoặc [docs/script_v2_standard.md](./docs/script_v2_standard.md) cho luồng ổn định `V2-OK`).
- Viết đủ 5 cặp = 10 câu thoại (`60–68` từ/câu, số viết thành chữ tiếng Việt, đưa neo giá lên giữa Phần 1, nêu tình huống dùng thật ở Phần 2, không emoji/từ nhạy cảm TikTok) kèm 10 `scene_prompts` biến hóa khớp từng Ảnh 4.
- Lưu ra JSON (`folder_number`, `product_name`, `scene_prompts`, `lines`) — `excel_v2ok_writer.py` tự kiểm tra QA lời thoại và **gộp gọn `【CẢNH QUAY】 + 【ĐỌC NGUYÊN VĂN LỜI THOẠI】` vào ngay cột riêng của sản phẩm (`Q`, `R`, `S`...)** trên sheet **`V3-Win`** (giúp chuẩn bị sẵn nhiều sản phẩm trước mà không đè cảnh của nhau):
  ```powershell
  python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\excel_v2ok_writer.py" `
    --script-json ".\scripts_folder<NN>.json" `
    --sheet "V3-Win"
  ```

## Skill nhỏ 5: Đẩy Bot Tele (`@GrokKian_bot`) & Tự Động Ghép Cặp Thành Phẩm
- Thực hiện batch tạo video bằng skill anh em `video-bot-tele` (`export_excel_jobs.ps1 -SheetName "V3-Win"` -> `@GrokKian_bot` -> `build_report.py`).
- Sau khi có báo cáo kiểm cặp, tự động ghép các cặp hợp lệ `X-1.mp4 + X-2.mp4` vào `<video_dir>\THANH_PHAM\` (bỏ qua cặp thiếu; thêm `--add-badge` nếu muốn gắn nhãn `"Giá có thể thay đổi khi hết khuyến mãi"` ở góc dưới phải vùng an toàn):
  ```powershell
  python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\auto_merge_pairs.py" `
    --video-dir "<CHANNEL_BASE_DIR>\video" `
    --results ".\folder<NN>_results.json" `
    --folder "<NN>" `
    --product "<PRODUCT_NAME>"
  ```
