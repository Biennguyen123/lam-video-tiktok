# Làm Video TikTok Affiliate 5 Chặng (`lam-video-tiktok` — Bản Kalodata Win V3)

Bộ skill & công cụ tự động hóa quy trình làm video review TikTok Affiliate (chủ yếu cho 2 ngành **Gia dụng đời sống** và **Túi xách / Thời trang**) theo mô hình **Human-in-the-loop**, đã nâng cấp đồng bộ 3 tầng theo cấu trúc các video AI doanh thu cao thực tế trên Kalodata:
- **Tầng 1 (Google Flow):** Tool **`khunghinh_win_pro`** tạo 4 nhóm khung hình ăn khách (`Tổng kho đông khách`, `POV đôi tay test công năng / mở ngăn`, `Đeo hoặc thành quả thực tế`, `3 ảnh solo nguyên liệu`).
- **Tầng 2 (Excel Bot Tele):** Sheet mới **`V3-Win`** trong `FORM LAM video 15s.xlsx` dùng nhịp cắt 3 cảnh mượt trong 15s (giữ nguyên sheet `V2-OK` cũ để đối chứng).
- **Tầng 3 (Lời thoại & Hậu kỳ):** Chuẩn kịch bản **`V3-Win`** (mở bằng lợi ích/tổng kho/biến hóa, neo giá sớm ở giữa Phần 1, tình huống dùng thật ở Phần 2) + tùy chọn gắn nhãn `"Giá có thể thay đổi khi hết khuyến mãi"` khi ghép cặp.

> Xem nhanh toàn bộ sơ đồ kết nối Graphify & luồng dữ liệu tại: [Sơ đồ Kết nối Tổng thể (Mermaid trên GitHub)](./docs/so_do_ket_noi_he_thong.md) hoặc mở bản tương tác offline [so_do_ket_noi.html](./docs/so_do_ket_noi.html).

```mermaid
flowchart LR
    K["1. Kalodata & Ảnh SP"] --> F["2. Google Flow (V2 ổn định / Win Pro thử nghiệm)"]
    F --> C["3. Smart-Crop 14% & Bảng Duyệt 127.0.0.1:8765"]
    C --> E["4. Excel (V2-OK ổn định / V3-Win test A/B)"]
    E --> B["5. Bot Tele (@GrokKian_bot) + auto_merge_pairs.py"]
```

---

## Danh sách các Skill nhỏ (Module chức năng) bên trong

Bạn có thể gọi **từng skill nhỏ riêng lẻ** hoặc yêu cầu chạy **trọn bộ 5 chặng liên hoàn**:

| STT | Tên skill nhỏ | Công dụng chính | Công cụ / File xử lý | Cách gọi nhanh bằng tiếng Việt |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Lọc sản phẩm & Video AI Win Kalodata** | Áp bộ lọc tối ưu cho tài khoản Kalodata Free 7 ngày (không tốn lượt xem thừa), chấm điểm 100đ (*Win + Dễ làm ảnh AI*), hoặc quét `Is AI video: Yes` để bóc tách cấu trúc đối thủ doanh thu cao. | [docs/kalodata_win_guide.md](./docs/kalodata_win_guide.md) | *"Tìm sản phẩm gia dụng win trên Kalodata cho tôi duyệt"* hoặc *"Xem video AI túi xách doanh thu cao trên Kalodata"* |
| **2** | **Tạo ảnh AI Google Flow (`khunghinh_win_pro`)** | Vận hành Flow Tool **`khunghinh_win_pro`**: chọn ngành (`Gia dụng` / `Túi xách`), AI tự điền *Tên thương hiệu + Thông tin SP + Lệnh bối cảnh* từ ảnh SP, tạo chuẩn `3 Solo + 6 hoặc 10 Ảnh tương tác` theo 3 khung hình win (`warehouse_crowd`, `pov_action`, `lifestyle_action`). | Flow Tool [`khunghinh_win_pro`](https://flow.google.com/project/85aa327f-160d-46ee-828f-ad737f87b66c/tool/e078d649-8011-4e13-8d06-0d6850c62c2d) | *"Mở Google Flow khunghinh_win_pro và tạo bộ 3 Solo + 10 ảnh tương tác"* |
| **3** | **Smart-Crop & Bảng Duyệt Ảnh + Kịch Bản** | Tự cắt sạch 14% đáy bỏ logo AI, zoom nổi bật `9:16` (`1080x1920`), mở **1 trang duyệt duy nhất** để bạn tự chỉnh lại cắt đáy/zoom từng ảnh, đọc & sửa trực tiếp 10 câu thoại cho "đã tai", rồi bấm 1 nút xuất vào `giai nen/<NN>/` + ghi Excel. | [scripts/smart_crop_and_review.py](./scripts/smart_crop_and_review.py) | *"Smart-crop thư mục ảnh vừa tải từ Flow và mở bảng duyệt ảnh + kịch bản cho folder 22"* |
| **4** | **Viết kịch bản & Cảnh quay `V3-Win`** | Tạo 5 cặp = 10 câu thoại `60–68` từ + 10 dòng **Đạo diễn cảnh biến hóa** khớp từng tấm Ảnh 4, gộp gọn chung vào **cột riêng của từng sản phẩm (`Q`, `R`, `S`...)** trên sheet **`V3-Win`** (làm sẵn nhiều sản phẩm trước, chạy Bot Tele sau không bao giờ bị đè cảnh của nhau). | [docs/script_v3_win_standard.md](./docs/script_v3_win_standard.md)<br>[docs/script_v2_standard.md](./docs/script_v2_standard.md)<br>[scripts/excel_v2ok_writer.py](./scripts/excel_v2ok_writer.py) | *"Viết 5 cặp kịch bản + cảnh quay V3-Win cho sản phẩm folder 22 và điền vào Excel"* |
| **5** | **Chạy Bot Tele & Ghép cặp thành phẩm** | Phối hợp với skill [video-bot-tele](https://github.com/Biennguyen123/video-bot-tele) gửi album 4 ảnh + script từ `V3-Win` lên `@GrokKian_bot`, tải `X-1.mp4` / `X-2.mp4`, bỏ qua cặp thiếu và tự ghép thành video ~30s hoàn chỉnh vào `video/THANH_PHAM/` (tùy chọn gắn nhãn giá `--add-badge`). | [scripts/auto_merge_pairs.py](./scripts/auto_merge_pairs.py)<br>+ `video-bot-tele` | *"Chạy Bot Tele sheet V3-Win folder 11 xong ghép cặp video thành phẩm luôn"* |
| **6** | **Sơ đồ Kết nối Hệ thống & Graphify** | Tài liệu tổng hợp 3 sơ đồ Mermaid (5 chặng, kết nối giữa các repo & Graphify `video-bot-tele-app`, luồng dữ liệu 1 sản phẩm) kèm trang HTML tương tác offline để tra cứu nhanh bất cứ lúc nào. | [docs/so_do_ket_noi_he_thong.md](./docs/so_do_ket_noi_he_thong.md)<br>[docs/so_do_ket_noi.html](./docs/so_do_ket_noi.html) | *"Vẽ lại sơ đồ kết nối của quy trình TikTok Affiliate"* |
| **7** | **Tạo Thoại Từ Ảnh Bằng Gemini (0 Tốn Token Antigravity)** | Chuyển toàn bộ khâu đọc ảnh sản phẩm + viết 5 cặp thoại 15s + tự sửa QA sang Gemini API (`gemini_script_gen.py`) hoặc tạo Gem trên Gemini Web (`gemini_gem_instruction.md`), giúp tiết kiệm gần như toàn bộ token trên Antigravity. | [scripts/gemini_script_gen.py](./scripts/gemini_script_gen.py)<br>[docs/gemini_gem_instruction.md](./docs/gemini_gem_instruction.md)<br>Skill: `tao-thoai-gemini` | *"Tạo thoại từ ảnh sản phẩm trong thư mục này bằng Gemini cho folder 22"* |

---

## Yêu cầu trước khi sử dụng

1. **Môi trường trên Windows:**
   - **Python 3.11+** với các thư viện: `pillow`, `numpy`, `openpyxl`, `google-genai` (`pip install pillow numpy openpyxl google-genai`).
   - **Biến môi trường hoặc file `.env`** chứa `GEMINI_API_KEY` (dùng cho `gemini_script_gen.py`, tuyệt đối không đẩy lên GitHub).
   - **FFmpeg** đã cài và nằm trong `PATH`.
   - **PowerShell 5.1+** và Microsoft Excel (nếu giữ `FORM LAM video 15s.xlsx` mở trên OneDrive).
2. **Tài khoản & Skill đi kèm:**
   - **Telegram MCP + skill [`video-bot-tele`](https://github.com/Biennguyen123/video-bot-tele)**: Cần cài đặt sẵn nếu dùng Chặng 5.
   - **Google Flow (`khunghinh_win_pro`)**: Đăng nhập tài khoản Google trên trình duyệt khi chạy Chặng 2.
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

### Chặng 4: Tạo Thoại Bằng Gemini (Tiết kiệm Token) & Ghi Excel
```powershell
# (A) Tạo 10 câu thoại trực tiếp từ ảnh SP bằng Gemini API (không tốn token Antigravity)
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\gemini_script_gen.py" `
  --image-dir "D:\OneDrive\kenh tiktok\Tui xach\video\be nho\10-1216 - gia dung tui xach  -  chua dang\giai nen\22" `
  --channel "tui_xach" `
  --mode "V2-OK" `
  --folder "22" `
  --out ".\scripts_folder22.json"

# (B) Kiểm tra độ dài từ, chữ số và từ nhạy cảm trước (chưa ghi file)
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\excel_v2ok_writer.py" `
  --script-json ".\scripts_folder22.json" `
  --sheet "V2-OK" `
  --dry-run

# (C) Ghi trực tiếp vào cột trống tiếp theo của sheet V2-OK (hoặc V3-Win)
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\excel_v2ok_writer.py" `
  --script-json ".\scripts_folder22.json" `
  --sheet "V2-OK"
```

### Chặng 5: Xuất job từ `V3-Win` & Ghép cặp thành phẩm (`X-1.mp4` + `X-2.mp4`)
```powershell
# 1. Xuất danh sách job từ sheet V3-Win cho Bot Tele
powershell -NoProfile -ExecutionPolicy Bypass -File "$env:USERPROFILE\.gemini\config\skills\video-bot-tele\scripts\export_excel_jobs.ps1" `
  -FolderNumber "11" `
  -ExcelPath "D:\OneDrive\kenh tiktok\Tui xach\FORM LAM video 15s.xlsx" `
  -SheetName "V3-Win" `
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

## Cài đặt & Cập nhật trên PC mới

### Cài đặt mới
```powershell
git clone https://github.com/Biennguyen123/lam-video-tiktok.git "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok"
```

### Cập nhật bản mới nhất từ GitHub
```powershell
cd "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok"
git pull
```

### Đẩy thay đổi mới lên GitHub
```powershell
cd "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok"
git add .
git commit -m "Update lam-video-tiktok skill"
git push
```
