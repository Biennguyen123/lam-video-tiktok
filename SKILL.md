---
name: lam-video-tiktok
description: >-
  Bo skill 5 chang tu dong hoa lam video TikTok Affiliate cho 2 nganh Gia dung
  doi song va Tui xach: (1) Loc san pham win Kalodata Free 7 ngay, (2) Tao anh
  AI Google Flow khunghinhchuan V2, (3) Smart-crop 9:16 bo logo AI + trang duyet
  anh 1-click, (4) Viet kich ban 15s V2 ghi Excel V2-OK, (5) Day Bot Tele
  @GrokKian_bot va ghep cap video thanh pham. Dung khi nguoi dung hoi tim san
  pham win Kalodata, tao/cat/duyet anh Flow, viet kich ban V2-OK, hoac chay
  tron quy trinh lam video TikTok.
---

# Quy trình 5 Chặng Làm Video TikTok (`lam-video-tiktok`)

Thư mục skill tự chứa: `C:\Users\Admin\.gemini\config\skills\lam-video-tiktok\` (xem [README.md](./README.md) để xem danh sách các skill nhỏ và hướng dẫn nhanh).

Cấu hình 2 kênh mặc định (`gia_dung` & `tui_xach`): [config/channels.json](./config/channels.json).

---

## Skill nhỏ 1: Săn & Chấm Điểm Sản Phẩm Win Kalodata (Free 7 ngày)
- Đọc [docs/kalodata_win_guide.md](./docs/kalodata_win_guide.md).
- Nếu chưa đăng nhập Kalodata trên trình duyệt, nhắc người dùng đăng nhập bằng tài khoản Free 7 ngày hiện tại (hoặc nhận ảnh chụp bảng danh sách).
- Áp bộ lọc ngành (`Gia dụng đời sống` / `Túi xách`) ít tốn lượt xem chi tiết, chấm điểm 100đ (`Win + Dễ tạo ảnh Google Flow V2`), xuất Top 5–10 ứng viên để người dùng duyệt.
- Sau khi duyệt, lấy ảnh sản phẩm gốc sắc nét + 4 thông tin thật (tên SP, giá hiển thị, 3–4 thông số thật, đánh giá/lượt bán/chính sách đổi trả).

## Skill nhỏ 2: Tạo Ảnh AI Google Flow (`khunghinhchuan V2`)
- URL Flow Tool V2: `https://flow.google.com/project/85aa327f-160d-46ee-828f-ad737f87b66c/tool/117374a6-f86a-4eca-b7ad-35dbc5937409`
- **Tuyệt đối không chỉnh sửa bản backup gốc** `khunghinhchuan` (`46813d48-f900-427f-9d90-e584ef178737`).
- Trên `khunghinhchuan V2`: chọn đúng ngành (`Gia dụng đời sống` hoặc `Túi xách / Thời trang`), thả ảnh Người mẫu + Sản phẩm, bấm/kiểm tra **`AI Tự điền từ ảnh sản phẩm`**, chọn **`Bot Tele Nhỏ (3 Solo + 6 Người)`** hoặc **`Bot Tele Full (3 Solo + 10 Người)`**, tạo ảnh và tải về (`_SOLO_01..03` & `_MODEL_01..10`).

## Skill nhỏ 3: Smart-Crop Bỏ Watermark AI & Trang Duyệt Nhanh 1 Trang
- Chạy script cục bộ ngay trong thư mục skill:
  ```powershell
  python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\smart_crop_and_review.py" `
    --input-dir "<FLOW_DOWNLOAD_DIR>" `
    --base-dir "<CHANNEL_BASE_DIR>" `
    --folder "<NN>" `
    --serve
  ```
- Người dùng xem lưới ảnh trên trình duyệt, chỉnh zoom/cắt sâu nếu cần, chọn 3 ảnh Nguyên liệu (`1.png`, `2.png`, `3.png`) + các ảnh Người mẫu (`Girl_01.png`..) và bấm **Xuất vào giai nen (<NN>)**.

## Skill nhỏ 4: Viết Kịch Bản Thoại 15s V2 & Ghi Excel `V2-OK`
- Đọc [docs/script_v2_standard.md](./docs/script_v2_standard.md).
- Viết đủ 5 cặp = 10 câu thoại (`60–68` từ/câu, số viết thành chữ tiếng Việt, không emoji/từ nhạy cảm TikTok, chỉ dùng thông tin thật).
- Lưu ra JSON (`folder_number`, `product_name`, `lines`) và kiểm tra QA + ghi vào cột trống tiếp theo của `V2-OK` trong `FORM LAM video 15s.xlsx` (hỗ trợ cả khi Excel đang mở qua `EXCEL7` COM lẫn khi đóng file):
  ```powershell
  python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\excel_v2ok_writer.py" `
    --script-json ".\scripts_folder<NN>.json"
  ```

## Skill nhỏ 5: Đẩy Bot Tele (`@GrokKian_bot`) & Tự Động Ghép Cặp Thành Phẩm
- Thực hiện batch tạo video bằng skill anh em `video-bot-tele` (`export_excel_jobs.ps1` -> `@GrokKian_bot` -> `build_report.py`).
- Sau khi có báo cáo kiểm cặp, tự động ghép các cặp hợp lệ `X-1.mp4 + X-2.mp4` vào `<video_dir>\THANH_PHAM\` (tự bỏ qua cặp thiếu):
  ```powershell
  python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\auto_merge_pairs.py" `
    --video-dir "<CHANNEL_BASE_DIR>\video" `
    --results ".\folder<NN>_results.json" `
    --folder "<NN>" `
    --product "<PRODUCT_NAME>"
  ```
