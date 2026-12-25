# Làm Video TikTok Affiliate 5 Chặng (`lam-video-tiktok` — Hỗ trợ `V2-OK` Ổn Định & `Storyboard-Auto`)

Bộ skill & công cụ tự động hóa quy trình làm video review TikTok Affiliate (chủ yếu cho 2 ngành **Gia dụng đời sống** và **Túi xách / Thời trang**) theo mô hình **Human-in-the-loop**, gồm **2 luồng tách bạch hoàn toàn**:
- **Luồng Sản xuất Ổn định (`V2-OK`):** Giữ nguyên sheet `V2-OK`, `export_excel_jobs.ps1`, và 2 tool Flow `khunghinhchuan` / `khunghinhchuan V2`.
- **Luồng Kiểm soát Tình tiết (`Storyboard-Auto`):** Dùng tool Flow mới **`khunghinh_storyboard_v4`** tự phân tích sản phẩm tạo **11 ảnh (`2 SOLO + 4 ACT công năng thật + 5 MOD`)** (đã bỏ lỗi dải sàn ghép ngang 20% ở đáy) -> Smart-crop & phân 3 nhóm -> Gemini API đọc chính ảnh `ACT`/`MOD` đã duyệt để ghép `clip_images[10]` + viết 10 kịch bản & 3 bước chuyển cảnh bám đích danh 4 ảnh -> Giữ nguyên 100% khung luật `$F$2`/`$E$2` của `V2-OK` -> Xuất job độc lập qua `storyboard_job_exporter.py`.

> Xem nhanh toàn bộ sơ đồ kết nối Graphify & luồng dữ liệu tại: [Sơ đồ Kết nối Tổng thể (Mermaid trên GitHub)](./docs/so_do_ket_noi_he_thong.md) hoặc mở bản tương tác offline [so_do_ket_noi.html](./docs/so_do_ket_noi.html).

```mermaid
flowchart LR
    K["1. Kalodata & Ảnh SP"] --> F["2. Google Flow (V2 ổn định / khunghinh_storyboard_v4)"]
    F --> C["3. Smart-Crop 14% & Bảng Duyệt 3 Nhóm SOLO/ACT/MOD"]
    C --> G["4a. Gemini Vision (0 tốn token Antigravity)"]
    G --> E["4b. Excel (V2-OK ổn định / Storyboard-Auto)"]
    E --> B["5. storyboard_job_exporter.py -> @GrokKian_bot -> auto_merge_pairs.py"]
```

---

## Danh sách các Skill nhỏ (Module chức năng) bên trong

Bạn có thể gọi **từng skill nhỏ riêng lẻ** hoặc yêu cầu chạy **trọn bộ 5 chặng liên hoàn**:

| STT | Tên skill nhỏ | Công dụng chính | Công cụ / File xử lý | Cách gọi nhanh bằng tiếng Việt |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Lọc sản phẩm & Video AI Win Kalodata** | Áp bộ lọc tối ưu cho tài khoản Kalodata Free 7 ngày (không tốn lượt xem thừa), chấm điểm 100đ (*Win + Dễ làm ảnh AI*), hoặc quét `Is AI video: Yes` để bóc tách cấu trúc đối thủ doanh thu cao. | [docs/kalodata_win_guide.md](./docs/kalodata_win_guide.md) | *"Tìm sản phẩm gia dụng win trên Kalodata cho tôi duyệt"* hoặc *"Xem video AI túi xách doanh thu cao trên Kalodata"* |
| **2** | **Tạo ảnh AI Google Flow (`khunghinh_storyboard_v4` & `khunghinh_win_pro`)** | Vận hành Flow Tool **`khunghinh_storyboard_v4`** tự phân tích sản phẩm sinh **11 ảnh (`2 SOLO + 4 ACT công năng thật + 5 MOD`)** không có dải sàn 20% dưới đáy; giữ nguyên 2 bản `khunghinhchuan` & `khunghinhchuan V2` cho luồng ổn định. | Flow Tool [`khunghinh_storyboard_v4`](https://flow.google.com/project/85aa327f-160d-46ee-828f-ad737f87b66c/tool/97a1cd23-e414-4908-af48-a6ec797dbe6d)<br>[`khunghinh_win_pro`](https://flow.google.com/project/85aa327f-160d-46ee-828f-ad737f87b66c/tool/e078d649-8011-4e13-8d06-0d6850c62c2d) | *"Mở Google Flow khunghinh_storyboard_v4 tạo bộ 2 SOLO + 4 ACT + 5 MOD"* |
| **3** | **Smart-Crop & Bảng Duyệt 3 Nhóm (`SOLO / ACT / MOD`)** | Tự cắt sạch 14% đáy bỏ logo AI, phân 3 nhóm `SOLO / ACT / MOD` (vẫn tương thích `1..3 + Girl_xx` cho `V2-OK`), hiển thị 4 ảnh ghép cho từng clip bên cạnh Diễn biến 3 bước & Lời thoại để duyệt 1 trang. | [scripts/smart_crop_and_review.py](./scripts/smart_crop_and_review.py) | *"Smart-crop thư mục ảnh Flow và mở bảng duyệt Storyboard-Auto cho folder 22"* |
| **4** | **Viết kịch bản & Ghi Excel (`V2-OK` & `Storyboard-Auto`)** | Kiểm đếm QA, clone nguyên vẹn luật `V2-OK` sang sheet **`Storyboard-Auto`** (giữ `Match-Cut`, giọng nói, vùng an toàn; ghi `clip_images` ở hàng 14) hoặc ghi `V2-OK`/`V3-Win` vào cột riêng (`Q..`) qua EXCEL7 COM. | [docs/script_storyboard_auto.md](./docs/script_storyboard_auto.md)<br>[docs/script_v2_standard.md](./docs/script_v2_standard.md)<br>[scripts/excel_v2ok_writer.py](./scripts/excel_v2ok_writer.py) | *"Ghi kịch bản Storyboard-Auto folder 22 vào Excel"* |
| **5** | **Xuất Job Độc lập, Chạy Bot Tele & Ghép cặp** | Xuất job từ `Storyboard-Auto` qua `storyboard_job_exporter.py` (đúng 4 ảnh riêng từng clip, chống đè `max_pair + 1`, tách biệt `export_excel_jobs.ps1`), gửi `@GrokKian_bot` và ghép cặp thành phẩm vào `video/THANH_PHAM/`. | [scripts/storyboard_job_exporter.py](./scripts/storyboard_job_exporter.py)<br>[scripts/auto_merge_pairs.py](./scripts/auto_merge_pairs.py)<br>+ `video-bot-tele` | *"Xuất 1 cặp test A/B Storyboard-Auto folder 22 và chạy Bot Tele"* |
| **6** | **Sơ đồ Kết nối Hệ thống & Graphify** | Tài liệu tổng hợp 3 sơ đồ Mermaid (5 chặng, kết nối giữa các repo & Graphify `video-bot-tele-app`, luồng dữ liệu 1 sản phẩm) kèm trang HTML tương tác offline để tra cứu nhanh bất cứ lúc nào. | [docs/so_do_ket_noi_he_thong.md](./docs/so_do_ket_noi_he_thong.md)<br>[docs/so_do_ket_noi.html](./docs/so_do_ket_noi.html) | *"Vẽ lại sơ đồ kết nối của quy trình TikTok Affiliate"* |
| **7** | **Tạo Thoại & Ghép 4 Ảnh Bằng Gemini (0 Tốn Token Antigravity)** | Chạy ẩn qua Gemini API (`gemini_script_gen.py`) hỗ trợ cả **`V2-OK`** lẫn **`Storyboard-Auto`** (đọc tới 11 ảnh `SOLO`/`ACT`/`MOD` -> ghép `clip_images[10]` + viết 10 câu thoại khớp cảnh + 10 mô tả 3 bước `Ảnh 1-2 -> Ảnh 3 -> Ảnh 4`), tự sửa QA rồi mở Bảng Duyệt (`--review`). | [scripts/gemini_script_gen.py](./scripts/gemini_script_gen.py)<br>[docs/gemini_gem_instruction.md](./docs/gemini_gem_instruction.md)<br>[companion_skills/tao-thoai-gemini/SKILL.md](./companion_skills/tao-thoai-gemini/SKILL.md) | *"Tạo kịch bản Storyboard-Auto bằng Gemini cho ảnh folder 22 và mở bảng duyệt"* |

---

## Yêu cầu trước khi sử dụng

1. **Môi trường trên Windows:**
   - **Python 3.11+** với các thư viện: `pillow`, `numpy`, `openpyxl`, `google-genai` (`pip install pillow numpy openpyxl google-genai`).
   - **Biến môi trường hoặc file `.env`** chứa `GEMINI_API_KEY` (dùng cho `gemini_script_gen.py`, tuyệt đối không đẩy lên GitHub).
   - **FFmpeg** đã cài và nằm trong `PATH`.
   - **PowerShell 5.1+** và Microsoft Excel (nếu giữ `FORM LAM video 15s.xlsx` mở trên OneDrive).
2. **Tài khoản & Skill đi kèm:**
   - **Telegram MCP + skill [`video-bot-tele`](https://github.com/Biennguyen123/video-bot-tele)**: Cần cài đặt sẵn nếu dùng Chặng 5.
   - **Google Flow (`khunghinh_storyboard_v4` & `khunghinh_win_pro`)**: Đăng nhập tài khoản Google trên trình duyệt khi chạy Chặng 2.
   - **Kalodata (bản Free 7 ngày)**: Đăng nhập tài khoản hiện hành khi chạy Chặng 1.

---

## Hướng dẫn sử dụng chi tiết từng lệnh CLI (nếu chạy tay)

### Chặng 3: Smart-Crop & Mở trang duyệt ảnh 1 trang
```powershell
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\smart_crop_and_review.py" `
  --input-dir "D:\DuongDan\ThuMucAnhFlow" `
  --base-dir "D:\OneDrive\kenh tiktok\Men vigor\VIDEO\03-1218 - gia dung  -chua dang" `
  --folder "11" `
  --serve
```
- Trình duyệt mở `http://127.0.0.1:8765/`. Bấm **Zoom+ / Cắt sâu** hoặc **Nới rộng** nếu cần, tick chọn 3 ảnh Nguyên liệu (`1, 2, 3`) + ảnh Tương tác (`Girl_01..`), rồi bấm **Xuất vào giai nen (<NN>)**.

### Chặng 4: Tạo Thoại Bằng Gemini (Tiết kiệm Token) & Duyệt Trước Khi Ghi Excel
```powershell
# (A1) Luồng Storyboard-Auto (đọc ảnh SOLO/ACT/MOD đã duyệt -> ghép 4 ảnh + cảnh 3 bước + thoại -> mở Bảng Duyệt)
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\gemini_script_gen.py" `
  --image-dir "D:\OneDrive\kenh tiktok\Tui xach\video\be nho\10-1216 - gia dung tui xach  -  chua dang\giai nen\22" `
  --raw-dir "D:\OneDrive\kenh tiktok\Tui xach\video\be nho\10-1216 - gia dung tui xach  -  chua dang\giai nen\22" `
  --base-dir "D:\OneDrive\kenh tiktok\Tui xach\video\be nho\10-1216 - gia dung tui xach  -  chua dang" `
  --channel "tui_xach" `
  --mode "Storyboard-Auto" `
  --folder "22" `
  --out ".\scripts_storyboard_22.json" `
  --review

# (A2) Luồng V2-OK ổn định (tạo 10 câu thoại từ 1-3 ảnh SP và tự mở Bảng Duyệt --review)
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\gemini_script_gen.py" `
  --image-dir "D:\OneDrive\kenh tiktok\Tui xach\video\be nho\10-1216 - gia dung tui xach  -  chua dang\giai nen\22" `
  --raw-dir "C:\Users\Admin\Downloads\tải xuống" `
  --base-dir "D:\OneDrive\kenh tiktok\Tui xach\video\be nho\10-1216 - gia dung tui xach  -  chua dang" `
  --channel "tui_xach" `
  --mode "V2-OK" `
  --folder "22" `
  --out ".\scripts_folder22.json" `
  --review

# (B) Hoặc ghi trực tiếp JSON đã duyệt vào Excel (--sheet "Storyboard-Auto" hoặc "V2-OK")
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\excel_v2ok_writer.py" `
  --script-json ".\scripts_storyboard_22.json" `
  --sheet "Storyboard-Auto"
```

### Chặng 5: Xuất job & Ghép cặp thành phẩm (`X-1.mp4` + `X-2.mp4`)
```powershell
# 1a. Luồng Storyboard-Auto (độc lập, xuất đúng 4 ảnh [SOLO_01, SOLO_02, ACT_k, MOD_m] cho từng clip)
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\storyboard_job_exporter.py" `
  --script-json ".\scripts_storyboard_22.json" `
  --base-dir "D:\OneDrive\kenh tiktok\Tui xach\video\be nho\10-1216 - gia dung tui xach  -  chua dang" `
  --folder "22" `
  --max-pairs 1

# 1b. Luồng V2-OK ổn định (dùng nguyên bản export_excel_jobs.ps1)
powershell -NoProfile -ExecutionPolicy Bypass -File "$env:USERPROFILE\.gemini\config\skills\video-bot-tele\scripts\export_excel_jobs.ps1" `
  -FolderNumber "11" `
  -ExcelPath "D:\OneDrive\kenh tiktok\Tui xach\FORM LAM video 15s.xlsx" `
  -SheetName "V2-OK" `
  -BaseDir "D:\OneDrive\kenh tiktok\Men vigor\VIDEO\03-1218 - gia dung  -chua dang" `
  -OutJobsJson ".\folder11_jobs.json"

# 2. Sau khi tải video xong, ghép cặp thành phẩm (thêm --add-badge nếu muốn hiện nhãn giá vàng góc dưới phải)
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\auto_merge_pairs.py" `
  --video-dir "D:\OneDrive\kenh tiktok\Men vigor\VIDEO\03-1218 - gia dung  -chua dang\video" `
  --results ".\folder11_results.json" `
  --folder "11" `
  --product "Ke gia vi xoay" `
  --add-badge
```

---

## Cài đặt & Cập nhật trên PC mới (hoặc máy ở nhà)

### Cài đặt mới
```powershell
git clone https://github.com/Biennguyen123/lam-video-tiktok.git "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok"
git clone https://github.com/Biennguyen123/video-bot-tele.git "$env:USERPROFILE\.gemini\config\skills\video-bot-tele"
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.gemini\config\skills\tao-thoai-gemini" | Out-Null
Copy-Item "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\companion_skills\tao-thoai-gemini\SKILL.md" "$env:USERPROFILE\.gemini\config\skills\tao-thoai-gemini\SKILL.md" -Force
```

### Cập nhật bản mới nhất từ GitHub
```powershell
cd "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok"
git pull
Copy-Item ".\companion_skills\tao-thoai-gemini\SKILL.md" "$env:USERPROFILE\.gemini\config\skills\tao-thoai-gemini\SKILL.md" -Force
cd "$env:USERPROFILE\.gemini\config\skills\video-bot-tele"
git pull
```

### Đẩy thay đổi mới lên GitHub
```powershell
cd "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok"
git add .
git commit -m "Update lam-video-tiktok skill"
git push
```
