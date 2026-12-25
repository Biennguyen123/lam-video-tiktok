# Chuẩn Kịch Bản & Đạo Diễn 4 Ảnh (`Storyboard-Auto`)

Tài liệu này mô tả chuẩn **`Storyboard-Auto`** — luồng thử nghiệm tách biệt hoàn toàn khỏi `V2-OK` nhằm **kiểm soát 100% tình tiết video tùy theo công năng thật của từng sản phẩm**, không còn tình trạng cảnh quay tự bịa lệch lời thoại.

---

## 1. Tại sao tách riêng `Storyboard-Auto` khỏi `V2-OK`?

1. **Giữ nguyên 100% những gì đã giúp `V2-OK` mượt:** Toàn bộ khung luật `$F$2` / `$E$2` của `V2-OK` về tỉ lệ `9:16` `1080x1920`, vùng an toàn tránh 35% mép dưới/phải, màu chân thật điện thoại, **giọng nữ cố định sạch micro không echo**, giữ nguyên 100% hình dáng/logo sản phẩm, và luật **`Match-Cut / Hard-Cut` dứt khoát không mờ dần** đều được **sao chép nguyên vẹn**, không cắt bớt.
2. **Xóa bỏ xung đột "tình tiết không có ảnh":** Mỗi clip 15 giây nhận đúng 4 ảnh theo 3 vai trò:
   - **Ảnh 1 & Ảnh 2 (`SOLO_01`, `SOLO_02`):** 2 góc ảnh gốc sạch của chính sản phẩm để khóa chặt phom dáng, chất liệu, chữ/logo.
   - **Ảnh 3 (`ACT_k`):** Ảnh **tình tiết công năng thực tế đặc thù của chính sản phẩm đó** (ví dụ: túi xách -> đôi tay mở rộng kiểm tra ngăn A4, chỉnh dây đeo; gia dụng -> thao tác test thật trên mặt bàn/bếp). Do `khunghinh_storyboard_v4` tự phân tích ảnh sản phẩm sinh ra.
   - **Ảnh 4 (`MOD_m` — Last Frame):** Ảnh người mẫu giữ sản phẩm tự nhiên, kết nối mượt sang câu chốt giá / CTA.
3. **Đi theo Chiều thuận (Ảnh thật -> Kịch bản thật):** Gemini API đọc **đích danh tên file & hình ảnh của từng tấm `ACT` và `MOD`** đã duyệt để:
   - Ghép 10 bộ `clip_images[10] = [SOLO_01, SOLO_02, ACT_k, MOD_m]`.
   - Viết 10 câu thoại `60–67` từ khớp 100% những gì đang diễn ra trong `ACT_k` + `MOD_m`.
   - Viết 10 đoạn `scene_prompts[10]` chia đúng 3 bước bám đích danh 4 ảnh.

---

## 2. Cấu trúc `【CẢNH QUAY】` 3 Bước Trong Mỗi Ô Kịch Bản

```text
【CẢNH QUAY】
- Bước 1 (Giây 0-4, dùng Ảnh 1-2): Cận cảnh sắc nét chất liệu/phom dáng sản phẩm trong SOLO_01/SOLO_02.
- Bước 2 (Giây 4-10, dùng Ảnh 3): Match-Cut dứt khoát sang đúng hành động thực tế đang thấy trong ACT_k.
- Bước 3 (Giây 10-15, dùng Ảnh 4 Last Frame): Cắt mượt về người mẫu trong MOD_m đọc trọn câu cuối (nếu Phần 2 thì khẽ chỉ hướng giỏ hàng).
【ĐỌC NGUYÊN VĂN LỜI THOẠI】 <Câu thoại 60-67 từ khớp đúng hành động trên>
```

---

## 3. Quy tắc Chuẩn QA Lời Thoại (Giữ nguyên cho `Storyboard-Auto`)

- **Đủ 5 cặp = 10 câu** (`1-1`, `1-2`, ..., `5-2`), mỗi câu **60–67 từ** (giới hạn cứng 55–72 từ).
- **Xưng hô nhất quán 100%:** `gia_dung` (`em` – `anh chị`), `tui_xach` (`em` – `các bác` hoặc `các chị em mình`).
- **5 cặp mốc giá khác nhau ở 5 Phần 1** (`MỐC A`, `MỐC B` cao hơn giá bán thật 30–150% và giảm dần).
- **Không có chữ số `0-9`** (viết thành chữ tiếng Việt), **không emoji**, **không cụm từ văn mẫu quảng cáo**, **không làm tròn sai số sao/lượt bán thật trên ảnh**.

---

## 4. Quy trình Lệnh CLI Đầy Đủ

```powershell
# Bước 1: Tạo ảnh trên Google Flow Tool khunghinh_storyboard_v4 (2 SOLO + 4 ACT + 5 MOD)

# Bước 2: Smart-crop 14% đáy + Phân 3 nhóm + Bảng Duyệt & Xuất sang giai nen/<NN>/
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\smart_crop_and_review.py" `
  --input-dir "<THU_MUC_TAI_FLOW>" `
  --base-dir "<CHANNEL_BASE_DIR>" `
  --folder "<NN>" `
  --sheet "Storyboard-Auto" `
  --serve

# Bước 3: Gemini API đọc ảnh SOLO/ACT/MOD đã duyệt -> Tạo 10 bộ clip_images + scene_prompts + lines -> Mở Bảng Duyệt Tab 2
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\gemini_script_gen.py" `
  --image-dir "<CHANNEL_BASE_DIR>\giai nen\<NN>" `
  --raw-dir "<CHANNEL_BASE_DIR>\giai nen\<NN>" `
  --base-dir "<CHANNEL_BASE_DIR>" `
  --channel "tui_xach" `
  --mode "Storyboard-Auto" `
  --folder "<NN>" `
  --out ".\scripts_storyboard_<NN>.json" `
  --review

# Bước 4: Xuất Job JSON cho @GrokKian_bot (dùng --max-pairs 1 khi test A/B 1 cặp)
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\storyboard_job_exporter.py" `
  --script-json ".\scripts_storyboard_<NN>.json" `
  --base-dir "<CHANNEL_BASE_DIR>" `
  --folder "<NN>" `
  --max-pairs 1
```
