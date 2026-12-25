# Sơ đồ Kết nối Tổng thể Hệ thống TikTok Affiliate (`lam-video-tiktok`)

Tài liệu này mô tả toàn bộ sơ đồ kết nối giữa **Kalodata**, **Google Flow**, **Bộ tool Python cục bộ**, **Excel (`FORM LAM video 15s.xlsx`)**, **Telegram MCP (`@GrokKian_bot`)**, **`video-bot-tele-app` (đã index trên Graphify)** và **GitHub**.

---

## 1. Sơ đồ Tổng thể 5 Chặng (Tách bạch Luồng Ổn Định vs Nhánh Thử Nghiệm)

```mermaid
flowchart LR
    subgraph S1["1. Kalodata & Nguồn SP"]
        K1["Kalodata Free (7 ngày)"]
        K2["docs/kalodata_win_guide.md"]
        K3["hinh goc + test_input"]
        K2 --> K1 --> K3
    end

    subgraph S2["2. Google Flow (Tạo ảnh AI)"]
        C1["config/channels.json"]
        F1["khunghinhchuan (Gốc)"]
        F2["khunghinhchuan V2 (Backup)"]
        F3["khunghinh_win_pro (V3-Win)"]
        F4["khunghinh_storyboard_v4 (Storyboard-Auto: 2 SOLO + 4 ACT + 5 MOD)"]
        DL["Downloads / tai xuong"]
        C1 --> F2
        C1 --> F4
        K3 --> F2 --> DL
        K3 --> F4 --> DL
        F1 -.-> F2 -.-> F3 -.-> F4
    end

    subgraph S3["3. Cắt logo & Duyệt 1 trang"]
        SC["scripts/smart_crop_and_review.py (14% đáy · 3 nhóm)"]
        UI["Bảng Duyệt 127.0.0.1:8765"]
        GN["giai nen / NN (1..3+Girl_xx hoặc SOLO/ACT/MOD)"]
        DL --> SC --> UI --> GN
    end

    subgraph S4["4. Kịch bản & Excel"]
        GM["scripts/gemini_script_gen.py (0 tốn token Antigravity)"]
        D2["docs/script_v2_standard.md"]
        D4["docs/script_storyboard_auto.md"]
        EW["scripts/excel_v2ok_writer.py (QA + COM)"]
        X2["Excel Sheet: V2-OK (ỔN ĐỊNH)"]
        X4["Excel Sheet: Storyboard-Auto (TEST A/B 4 ảnh)"]
        GN --> GM --> UI
        UI --> EW
        D2 --> EW --> X2
        D4 --> EW --> X4
    end

    subgraph S5["5. Bot Tele & Ghép cặp"]
        PS["video-bot-tele: export_excel_jobs.ps1 (V2-OK)"]
        SJ["scripts/storyboard_job_exporter.py (Storyboard-Auto)"]
        BA["video-bot-tele-app (Graphify: 395 nodes)"]
        TG["Telegram MCP -> @GrokKian_bot"]
        RP["video-bot-tele: build_report.py"]
        MG["scripts/auto_merge_pairs.py -> THANH_PHAM"]
        GN --> PS
        GN --> SJ
        X2 --> PS --> TG
        X4 --> SJ --> TG
        X2 --> BA --> TG
        TG --> RP --> MG
    end
```

---

## 2. Sơ đồ Kết nối Giữa Các Repo & Graphify Workspace

```mermaid
flowchart TB
    RULE["GEMINI.md (Global Rule: Luôn cập nhật README + Sơ đồ trước khi Push)"]
    GH1["GitHub: Biennguyen123/lam-video-tiktok"]
    GH2["GitHub: Biennguyen123/video-bot-tele"]
    GH3["GitHub: Biennguyen123/video-bot-tele-app (395 nodes · 1,147 edges)"]
    GR["Graphify Workspace: nguyen-s-workspace-f0b310 (Free 3/3)"]

    RULE --> GH1
    RULE --> GH2
    GH1 <-->|"Chặng 5 gọi export_excel_jobs.ps1 & build_report.py"| GH2
    GH2 <-->|"Cùng dùng FORM LAM video 15s.xlsx & @GrokKian_bot"| GH3
    GH3 -->|"Đã index sẵn"| GR
    GH1 -.->|"Chờ trống slot Free để index"| GR
    GH2 -.->|"Chờ trống slot Free để index"| GR
```

### Chi tiết các module đã được Graphify index trong `Biennguyen123/video-bot-tele-app`
- `app/config.py` (`import_telegram_mcp_env()`, `BotSelectors`)
- `app/excel_bridge.py` (`write_folder_scripts()`, `_write_scripts_openpyxl()`)
- `app/telegram_client.py` (`.inspect_bot_messages()`, `.verify_phone_code()`)
- `app/bot_driver.py` (`_safe_click()`, điều khiển `@GrokKian_bot`)
- `app/claude_script_runner.py` (tự động hóa lấy kịch bản từ ảnh)
- `app/server.py`, `app/static/app.js`, `cli.py`

---

## 3. Luồng Dữ liệu Chi tiết Cho 1 Sản Phẩm (Từ Ảnh Gốc Đến Video Thành Phẩm)

```mermaid
sequenceDiagram
    actor User as Bạn (Duyệt tại các điểm chốt)
    participant Kalo as Kalodata / hinh goc
    participant Flow as Google Flow Tool
    participant Crop as smart_crop_and_review.py
    participant Excel as FORM LAM video 15s.xlsx
    participant Bot as @GrokKian_bot (Telegram MCP)
    participant Merge as auto_merge_pairs.py

    User->>Kalo: Chọn SP ngành Gia dụng / Túi xách
    Kalo->>Flow: Nạp ảnh SP sạch + ảnh Người mẫu
    Flow-->>User: Tải bộ ảnh (3 Solo + 6..10 Tương tác)
    User->>Crop: Chạy --serve mở http://127.0.0.1:8765/
    Crop-->>User: Cắt 14% đáy sạch logo + Hiện Tab Ảnh & Tab Kịch bản
    User->>Crop: Chỉnh cắt/zoom, sửa Cảnh & Lời thoại, bấm Chốt Duyệt
    Crop->>Excel: Lưu 1..3.png + Girl_01.. vào giai nen/NN/ & ghi cột Q/R/S
    User->>Bot: Chạy export_excel_jobs.ps1 -> gửi 4 ảnh + script (X-1, X-2)
    Bot-->>Merge: Tải về X-1.mp4 & X-2.mp4 + build_report.py
    Merge-->>User: Ghép cặp đủ vào video/THANH_PHAM/ (bỏ qua cặp thiếu)
```

---

> **Mẹo xem bản tương tác offline:** Tải/mở trực tiếp file [so_do_ket_noi.html](./so_do_ket_noi.html) trong trình duyệt bất kỳ để click từng nút và lọc riêng **Luồng ổn định (`V2-OK`)**, **Nhánh thử nghiệm (`V3-Win`)**, hoặc **Đã index Graphify**.
