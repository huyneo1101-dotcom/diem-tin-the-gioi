# Vận hành — log, Báo Mới, Google Drive, tab Cà phê, ghi chú — Điểm Tin Thế Giới

> Xẻ từ `CLAUDE.md` ngày 25/08/2026 để bản thi hành gọn lại (luật mục 31 của `~/.claude/CLAUDE.md`).
> **Nội dung giữ NGUYÊN VĂN, không cắt chữ nào** — chỉ đổi chỗ ở. Bản thi hành: [`../../CLAUDE.md`](../../CLAUDE.md).

## Tab "Cà phê" (ngoài chủ đề tin — thêm 24-25/07/2026)
Tab **☕ Cà phê**: tìm quán cà phê làm việc HN, xếp theo khoảng cách từ điểm xuất phát. **Mốc xuất phát THEO USER** (Huy chốt 25/07/2026: *"với ngừoi dùng huyneo thì chỉ để 2 điểm xuất phát mặc định… với ngừoi dùng lamgiaphat thì chỉ để điểm mặc định là Trường chinh (ẩn điểm mặc định … với người dùng này)"*) — `huyneo` → **Núi Trúc + Nguyễn Khuyến**; `lamgiaphat` → **Trường Chinh** (ẩn 2 mốc kia); user khác → không có mốc mặc định, tự lưu mốc riêng vào `localStorage dt.cafeLocs`. ⚠ Dòng này từng ghi gộp *"(Giảng Võ/Trường Chinh/GPS)"* — **sai cả cấu trúc lẫn địa danh** (mốc Giảng Võ đã đổi sang Núi Trúc), phát hiện 30/07 khi rà quy tắc chưa ghi. Nguồn sự thật là chú thích ngay trên `renderCafes` trong `index.html`, đừng sửa dòng này rời khỏi code. Dữ liệu `DATA.workCafes` (embed index.html); code `renderCafes`/`cf*`/CSS `.cf-*`. Scheduled task local **`cafe-rating-retry`** (`15 9 * * 2,5`) vét dần rating Google còn thiếu qua `scripts/cafe_ratings.py` (--missing/--apply), commit **`Cap nhat rating quan ca phe: ...`** — tiền tố này KHÔNG khớp gate email nên không gửi mail. Chi tiết: memory `diem-tin-tab-cafe`.
- ⛔ **KHÔNG nhận quán tính tiền theo giờ** (Huy chốt 04/12/2026: *"bỏ các quán tính tiền theo giờ."*) — study space, coworking thu phí ngồi theo giờ/ngày/gói đều loại; chỉ giữ quán trả tiền theo đồ uống. Thêm quán mới phải đọc bảng giá trên trang quán trước, chưa rõ cách tính tiền thì chưa thêm.

## Log & tự phục hồi (Routine tự động)
Routine chạy trong session mới (ephemeral) nên phải để lại dấu vết để chẩn đoán khi lỗi:
- **Log bắt buộc mỗi lần chạy**: ghi vào `logs/scan-<NGÀY-VN>.log` (ngày theo `TZ='Asia/Ho_Chi_Minh' date +%F`) các mốc: START, kết quả từng agent/phần, chạy script, và DONE/SKIP/FAIL kèm lý do. **Luôn commit + push file log** kể cả khi quét thất bại (git không cần mạng ngoài nên push được ngay cả khi WebSearch/WebFetch bị chặn) — đây là cách duy nhất biết Routine fail ở đâu.
- **Idempotent (chống chạy trùng)**: đầu mỗi lần chạy, `python3 scripts/state.py claim <pipeline>` (dùng `claim` để GIÀNH KHOÁ, không phải `check` — `check` chỉ hỏi, không chặn được phiên chạy chồng). exit 10 = buổi đó ĐÃ XONG · exit 11 = phiên khác đang chạy → cả hai: ghi log `SKIP`, push log, KẾT THÚC. exit 0 = quét bình thường, xong thì `state.py done <pipeline> "<tóm tắt>"` và commit `logs/state.json` kèm bản tin. **KHÔNG dùng `generatedAt` làm cờ** (xem mục trên).
- **Retry cho tới khi xong (xen kẽ CI/local từ 26/07/2026)**: bản tin SÁNG SỚM — local 04:00 → local 04:05 → CI 03:47/04:47 (lưới) → local 04:35/04:40 (vét); hạn chót tới tay 04:45. ⛔ Chuỗi lớp của bản tin TỐI (CI 20:47 → local 21:15 → CI 21:47, hạn chót email 22:00) **gỡ hẳn 18/09/2026** cùng phiên tối — giữ trong trí nhớ như bài học về cách tính biên ngược từ mốc CUỐI, không phải lịch đang chạy. **event-scan sáng — GỘP 28/07/2026: dùng CHUNG 4 mốc trên**, chạy NGAY SAU bản tin trong cùng session (không còn mốc 08:45/09:15/09:45/10:15 riêng). Nhờ khoá idempotent `state.py`, mốc nào thấy DONE/RUNNING thì tự SKIP; phiên chết giữa chừng thì 30' sau heartbeat thối, mốc kế cướp khoá quét lại. Cron local là giờ LOCAL (Asia/Ho_Chi_Minh), **KHÔNG phải UTC**; cron CI là UTC.
- **Cờ tách theo Ô `sang`/`toi`, không chỉ theo ngày.** Ô tự suy từ giờ VN lúc chạy (trước 14:00 = `sang`, từ 14:00 = `toi`), routine KHÔNG cần truyền gì thêm; chạy tay ngoài giờ thì ép bằng `--slot sang|toi`. Ý nghĩa của ô KHÁC nhau theo pipeline:
  - `drive-import` (Action 08:00 & 20:00) — đúng nghĩa 2 buổi/ngày: nếu so thuần theo ngày thì lô sáng DONE sẽ làm lô tối cùng ngày SKIP oan.
  - `web-scan` và `event-scan` (từ 18/09/2026 cùng 01 phiên/ngày buổi SÁNG) — ô còn lại KHÔNG phải "phiên thứ hai", nó là ô **CHẠY BÙ** khi máy ngủ. Ví dụ bản tin tối 24/07 không chạy được, mở máy 03:46 ngày 25 mới chạy bù → lần đó rơi vào ô `sang` nên KHÔNG chiếm ô `toi` của ngày 25, và bản tin tối 25 vẫn quét bình thường. **ĐỪNG "dọn cho gọn" thành mỗi pipeline một ô cố định** — làm vậy lần chạy bù sẽ ăn luôn suất của ngày mới, mất 1 bản tin.
  - Nhãn in ra đã nói rõ điều này (sửa 25/07/2026, `SLOT_LABELS` trong `state.py`): `web-scan [phien toi]` vs `web-scan [phien toi CHAY BU (sang som)]` — nhãn viết từ thời còn phiên tối, ca sáng nay chạy dưới nhãn `CHAY BU`, kệ nó. Trước đây in "web-scan buoi sang" khiến đọc log tưởng web có phiên sáng. Nhãn CHỈ là chữ hiển thị — khoá và `lastSuccess` vẫn dùng key `sang`/`toi`.

## Báo Mới — HAI nguồn, xử lý KHÁC NHAU (cập nhật 22/07/2026)
Action `sync-baomoi.yml` sinh 2 file, **cả hai chỉ giữ bài đăng trong 24H gần nhất** (lọc theo
timestamp thật của Báo Mới) và đúng 4 chủ đề của web. Cả hai đều thiếu `summary` + `significance`
(2 field guardrail bắt buộc) nên phải qua agent viết bổ sung.

| File | Nguồn | Cần cookie | Cách dùng |
|---|---|---|---|
| `baomoi-saved.json` | Bài **người dùng tự bookmark** | Có (`BAOMOI_COOKIE`) | Lấy **HẾT**, KHÔNG áp bộ lọc sở thích → section `baomoiNews` → `DATA.worldNews` kèm cờ `_baomoi` (nhãn 📌 Đã lưu) |
| `baomoi-topics.json` | **Quét chuyên mục công khai** (`the-gioi`, `kinh-te`, `khoa-hoc-cong-nghe`) | Không | **KHO ỨNG VIÊN** (~50–100 bài) → **đúng chủ đề là cho vào, KHÔNG có trần số lượng** (Huy chốt 02/08/2026, bỏ luật cũ «lấy ~3–6 bài tốt nhất») → `worldNews` như tin thường, KHÔNG gắn `_baomoi` |

```
python3 scripts/add_news.py --baomoi-pending   # in cả 2 nhóm, đã bỏ bài quá 24h + bài đã có trong DATA
```
### TRUY NGƯỢC VỀ NGUỒN GỐC (bắt buộc từ 23/07/2026)
Báo Mới là trang TỔNG HỢP — gần như mọi bài quốc tế trên đó đều dẫn lại từ một nguồn nước ngoài.
Agent 7 và 8 phải **tìm bài gốc** (nguồn chính thức → wire → báo quốc tế uy tín), **đăng trong 24h**,
**mở bằng WebFetch để xác nhận có thật**, rồi lấy `sourceName` + `sourceUrl` + `title` + `summary` +
`significance` theo bài gốc — **đổi cả tiêu đề lẫn URL**, không giữ cách đặt tiêu đề của bản dẫn lại.
- Không tìm được: **CẢ Agent 7 LẪN Agent 8 GIỮ link báo Việt Nam hoặc link Báo Mới, KHÔNG bỏ bài**
  (Huy chốt 02/08/2026, đổi luật cũ bắt Agent 8 bỏ bài rồi chọn ứng viên khác).
- Số liệu lấy theo bài gốc: bản dẫn lại hay làm tròn/rút gọn sai (thực tế 22/07 — "87 tỷ" thay vì
  87,6 tỷ; "tính tới 21/7" thay vì "hết năm tài khóa 30/9").
- **MỌI tin truy ngược từ Báo Mới — Agent 7 VÀ Agent 8 — phải thêm `"_baomoiUrl": "<link Báo Mới gốc>"`.**
  Thiếu nó thì: (a) `loadBaomoi` dedupe theo url + tiêu đề, đổi cả hai là bài trong `baomoi-saved.json`
  bị trộn lại thành tin THỨ HAI trên web; (b) `collect_existing_urls` mất dấu link cũ nên
  `--baomoi-pending` và **cổng Báo Mới** coi bài đó "chưa nạp" và phiên sau nạp lại y hệt — guardrail
  trùng URL không bắt được vì URL đã đổi sang nguồn gốc.
  ⚠️ **Sửa 27/07/2026:** trước đây mục này ghi "Agent 8 KHÔNG cần field này" — SAI, và đã gây lỗi thật:
  tin "Tàu 015-Trần Hưng Đạo thăm Manila" (ứng viên chuyên mục, đổi link sang qdnd.vn) nạp xong vẫn
  hiện trong danh sách chưa nạp, tối cùng ngày sẽ bị nạp lại. Lý do (b) vốn đã áp cho cả hai agent —
  câu miễn trừ cho Agent 8 mâu thuẫn với chính lý do đó.
- Đổi nguồn cho tin ĐÃ nằm trong `DATA` thì dùng `scripts/replace_source.py` (giữ nguyên vị trí
  trong mảng; xoá rồi chèn lại sẽ làm tin nhảy lên đầu, mất thứ tự thời gian).

**Ứng viên không được chọn → tự vào mục 🚫 Bị loại** (người dùng 👍 để cứu lên bản tin). Agent KHÔNG
phải liệt kê lại — `add_news.py` tự đọc `baomoi-topics.json` và lấy phần chưa dùng. **KHÔNG CÓ TRẦN**
(Huy chốt 02/08/2026: *"bị loại chỉ là những bài không đúng chủ đề hoặc không nằm trong khung ngày
cho phép. không có số lượng tối đa cho bài bị loại"*; hai hằng số `REJECTED_PER_RUN`/
`BAOMOI_REJECT_PER_RUN` gỡ hẳn 22/08/2026). Vòng xoay 4 chuyên mục **giữ lại nhưng nay chỉ quyết THỨ
TỰ hiện trên web**, không quyết bài nào bị cắt: xoay theo CNQS → Ngoại giao → Kinh tế → Chính trị nên
mục thích hơn nổi lên trước. Tin agent CHỦ ĐỘNG loại xếp TRƯỚC ứng viên Báo Mới trong danh sách.
⛔ **Đừng vá bằng cách hạ hai hằng số về 0** — đã thử 02/08 và hỏng CÂM ngược ý (vế phải âm cắt sạch
nhánh tin agent loại). Cổng canh: `tests/test-cong-bi-loai.py` (14 ca · 12 bản hỏng).

### 🚪 CỔNG BÀI ĐƯỢC 👍 (dựng 22/08/2026)
Huy chốt 02/08/2026: *"tự tổng hợp những bài bị loại được bấm nút thích hằng ngày để thêm vào lần
gửi tin tiếp theo (miễn vẫn đúng các tiêu chí)"*. `add_news.py` in cổng này ở **cả hai** lệnh phiên
quét bắt buộc chạy, ngay sau cổng Báo Mới. Thấy cổng còn bài thì **phải xử lý từng bài**: nạp nếu
vẫn đúng khung ngày + chủ đề + không trùng, HOẶC ghi lý do vào `logs/loai-tin.md`.

**Đường dữ liệu** (đừng đo lại): nút 👍 trên thẻ Bị loại gọi `castVote` → bảng `votes` Supabase,
khoá `item_id` chính là `sourceUrl`. View công khai **`vote_thich_theo_bai`** gom theo `item_id`,
chỉ `v=1`, cửa sổ 21 ngày, KHÔNG kèm `user_id`, chỉ cấp quyền `SELECT`. `sync-preferences.yml` kéo
về `preferences.json` field **`liked`**.
- ⚠ **KHÔNG dùng được `vote_items`** — view đó gom theo TIÊU ĐỀ nên không trả về địa chỉ bài.
- ⚠ **KHÔNG dùng được `dt.promoted`** — nút *kéo vào Bài mới* chỉ ghi localStorage máy người đọc.
- ⚠ **Cổng đọc THẲNG danh sách 👍, KHÔNG giao với `rejectedNews`**: mục Bị loại tự dọn sau
  `REJECTED_KEEP_DAYS` = 1 ngày, nên bài 👍 muộn đã biến mất. Đo 22/08: 21 bài đã 👍 mà chưa nạp,
  **không bài nào** còn nằm trong mục Bị loại — giao hai tập là mất sạch.
- Cửa sổ nêu lại: `BI_LOAI_THICH_SO_NGAY` = 7 ngày kể từ lúc BẤM 👍, không phải từ ngày đăng bài.
- **Fail về phía KÊU:** `preferences.json` không đọc được, hoặc thiếu hẳn field `liked` (workflow
  `sync-preferences` chết), thì cổng in ĐỎ — im ở đó không phân biệt được với «không có bài nào».
**Tổng mục Bị loại không cap theo số lượng** — chỉ giới hạn lượng thêm mỗi lần, để một lô ~80 ứng viên
Báo Mới không nhấn chìm loại tin giá trị hơn: tin ĐÚNG GU mà agent phải loại vì ngày/nghi trùng.

**Tự dọn mục quá 2 ngày** (`REJECTED_KEEP_DAYS = 1`): tính theo `addedAt` = **ngày được ĐƯA VÀO mục**,
KHÔNG phải ngày đăng bài — nên nhóm "tin đúng gu vừa rơi khỏi khung 3–7 ngày" vẫn vào được như cũ,
chỉ là nằm trong mục 2 ngày rồi tự rụng. Trạng thái ổn định ~80 mục (4 lô × 20), không phình vô hạn.
Mục cũ chưa có `addedAt` được đóng dấu ngày hiện tại để sống thêm một vòng thay vì biến mất ngay.
> ⚠️ Tin người dùng đã 👍 "kéo vào Bài mới" (`PROMOTED`) trước đây CHỈ lưu id trong localStorage
> `dt.promoted` rồi render lại từ `DATA.rejectedNews` — dọn mục là mất luôn tin đã cứu. Đã vá
> 22/07/2026: `rescueItem()` lưu thêm snapshot vào `dt.promotedSnap` và `rescuedItems()` fallback
> sang snapshot (đúng cách tính năng "Lưu tin"/`dt.fav` vẫn làm). Đã test trên trình duyệt thật.
Lệnh này **tự loại bài ngoài khung ngày** trước khi tới tay agent — nếu Action lỗi và file trong
repo là bản cũ, agent sẽ không nhìn thấy bài quá hạn, tránh việc guardrail chặn NGUYÊN LÔ và mất
cả bản tin. `baomoiNews` áp đúng khung ngày như tin thường (chốt chặn lớp hai).

**Không có chuyên mục quân sự riêng trên Báo Mới** (`quan-su`, `chinh-tri` đều 404 — đã kiểm chứng
22/07/2026); bài quân sự nằm lẫn trong `the-gioi`, bộ từ khoá `CAT4` ở đầu `scripts/baomoi_sync.py`
nhặt ra. Trang chuyên mục là Next.js: dữ liệu nằm trong `<script id="__NEXT_DATA__">`, item có
shape GIỐNG HỆT item của API bài đã lưu nên `baomoi_topics.py` dùng lại `normalize()` của
`baomoi_sync.py`. Quét chuyên mục chạy TRƯỚC và độc lập với bước cần cookie — cookie hết hạn
(err -801, xem `docs/baomoi-sync.md`) thì vẫn còn nguồn này.

`loadBaomoi` trong `index.html` VẪN GIỮ, thành đường nhanh: bài vừa bookmark hiện ngay trên web
mà không phải chờ tới phiên quét kế tiếp; khi phiên quét đã nạp bài đó vào `DATA` thì `loadBaomoi`
tự bỏ qua (nó dedupe theo tiêu đề). Nó đọc thẳng `baomoi-saved.json` nên tự động cũng chỉ hiện
bài trong 24h. Không có tab riêng, KHÔNG phân tích sở thích.
Khi Action fail vì cookie hết hạn (err -801) → làm mới cookie theo `docs/baomoi-sync.md`.
Endpoint chỉ cần cookie, KHÔNG kiểm tra `sig` (đã kiểm chứng 18/07/2026). Bộ lọc chủ đề:
`CAT4` ở đầu `scripts/baomoi_sync.py`.

## Nhập tin từ Google Drive (pipeline `drive-import`)

> ### ⛔ ĐÃ TẮT LỊCH 30/07/2026 (Huy chốt) — chỉ còn chạy tay
> Workflow **giữ nguyên, không xoá**; chỉ bỏ `schedule`, còn `workflow_dispatch`. Chạy lại bằng
> `gh workflow run import-news-from-drive.yml`. Hai lý do, đều đo được:
> **01. Nguồn đã khô.** `logs/state.json` → `drive-import.lastSuccess.sang = 2026-07-21`; mọi phiên từ
> 22/07 tới 29/07 ghi note *"khong tim thay file ban-tin-chien-luoc nao"*, log ngày đều đúng 261 byte
> cùng một khuôn. 09 ngày chạy không ra tin mà workflow vẫn báo `success` — chết câm, bảng CI vẫn xanh.
> **02. Nó là workflow tự động CUỐI CÙNG hợp nhất file dùng chung bằng rebase.** Bước "Commit if
> changed" `git add index.html logs/` rồi `git pull --rebase` — cùng lớp lỗi đã gây sự cố sổ đã gửi
> sáng 30/07. Phiên quét local sáng 30/07 chạy bù lúc 07:41 và 07:48, cách mốc 07:23 đúng **18 phút**.
> **Bật lại lịch thì phải vá khối commit trước** — cổng `.github/scripts/kiem_luat_push.py` chặn cứng
> (mục dưới). Và **đừng bê nguyên `ghi_so_push.py` sang**: sổ là append-only nên git hợp nhất được, còn
> `index.html` thì không — hai lô tin cùng chèn vào đầu mảng `DATA.news` là xung đột văn bản gần như
> chắc chắn. Đường đúng cho file này: push bị từ chối → `fetch` → bỏ lô của mình → **chạy lại
> `add_news.py`** với chính `/tmp/new_items.json` trên đỉnh mới (nó dedupe theo URL) → commit → push.

Action `import-news-from-drive.yml` (trước đây 08:00 & 20:00 VN) tìm **mọi** file `ban-tin-chien-luoc-YYYY-MM-DD-HHMM-ICT.json`
trong khung 2 ngày trên Drive, **gộp tất cả thành 1 batch** (dedupe theo URL — ấn bản mới thắng; item ngoài
khung 2 ngày bị đẩy sang `rejectedNews` thay vì làm hỏng cả lô), rồi chạy `add_news.py`. Cần secret
`GOOGLE_DRIVE_FOLDER_ID` + `GDRIVE_API_KEY`. Log: `logs/gdrive-<ngày>.log` + `logs/state.json`.
**KHÔNG tạo routine Claude làm việc này nữa** — trước đây có cả routine Claude lẫn Action cùng nhập, trùng việc.
> Lỗi cũ đã sửa 21/07/2026: script xử lý từng file rồi cùng ghi đè `/tmp/new_items.json`, nên khi Drive có
> 2 ấn bản thì file chạy sau (ấn bản CŨ hơn) xoá sạch kết quả của ấn bản mới → mất tin âm thầm.

## Ghi chú vận hành
- **Hai routine nằm ở ĐÂU** (cập nhật 28/07/2026): đều là **scheduled task LOCAL trên máy Mac của Huy**, không phải routine trên claude.ai. Quản lý ở mục "Scheduled" trên sidebar, hoặc bằng tool `mcp__scheduled-tasks__*`. Cron **giờ LOCAL (Asia/Ho_Chi_Minh), KHÔNG phải UTC**. **NGUỒN SỰ THẬT về quy trình nằm TRONG REPO** (`docs/routine-web-scan.md` — `docs/routine-event-scan.md` từ 28/07/2026 chỉ còn là stub trỏ sang đó, xem banner đầu file đó); SKILL.md của các **scheduled task** (`~/.claude/scheduled-tasks/<taskId>/SKILL.md`) giờ chỉ là stub 5 dòng Read file repo tương ứng — **sửa quy trình thì sửa file trong docs/, ĐỪNG đụng stub**.

  ⚠️ **"Stub" ở đây CHỈ nói về `~/.claude/scheduled-tasks/*/SKILL.md`, KHÔNG phải `.claude/skills/quet-tin/SKILL.md` trong repo** (làm rõ 29/07/2026 sau khi câu cũ bị đọc thành mâu thuẫn). Skill `quet-tin` **là playbook NỘI DUNG thật, 460+ dòng, KHÔNG được rút thành stub**: `docs/routine-web-scan.md` Bước 2 và `.github/prompts/web-scan-ci.md` đều bảo phiên quét *"Đọc file `.claude/skills/quet-tin/SKILL.md` và làm ĐÚNG playbook trong đó"* — cho nó trỏ ngược lại `docs/` là **vòng tròn**, cả CI lẫn local mất sạch playbook. Phân vai: skill giữ **NỘI DUNG quét** (5 chủ đề, agent, guardrail, `scan-gaps.json`, phụ lục nguồn) · `docs/routine-web-scan.md` giữ **QUY TRÌNH CHẠY** (lịch, khoá, commit/push) · CLAUDE.md giữ **phạm vi + nguồn**. Bảng phân vai đầy đủ nằm ở đầu chính skill đó.

  | taskId | cron | Nguồn sự thật quy trình | Việc |
  |---|---|---|---|
  | `web-scan-diem-tin` | `30 4,5 * * *` (DỰ PHÒNG phiên SÁNG SỚM, sau CI 03:47/04:47) | `docs/routine-web-scan.md` (Bước 1-3 = bản tin, **Bước 4 = event-scan gộp**) | Bản tin 5 chủ đề **+ sự kiện/tập trận/think-tank** — phiên sáng sớm |
  | ~~`web-scan-diem-tin-toi`~~ | **BỎ HẲN 18/09/2026** (chỉ thị Huy: *"không phải quét và gửi buổi tối nữa đâu"*); plist trong `~/Library/LaunchAgents/_tat-hd-va-diemtin-toi/` | ~~mục "PHIÊN TỐI" của `docs/routine-web-scan.md`~~, nay là nhật ký vấp | — |
  | ~~`event-scan-diem-tin`~~ | **TẮT 28/07/2026** (`enabled: false`, không xoá) | ~~`docs/routine-event-scan.md`~~ | Việc gộp vào `web-scan-diem-tin` (dòng trên), xem banner `docs/routine-event-scan.md` |

  Mốc CHÍNH là workflow GitHub Actions `claude-web-scan.yml` (chạy `claude -p` với prompt
  `.github/prompts/web-scan-ci.md`, secret `CLAUDE_CODE_OAUTH_TOKEN`, máy Mac tắt vẫn chạy; xong tự
  kích notify-email/notify-morning/notify-push qua `gh workflow run`). **`claude-event-scan.yml` đã
  XOÁ 28/07/2026** — việc của nó nay nằm ở BƯỚC 6 trong CHÍNH `web-scan-ci.md`, chạy khi CI xác định
  mình đang ở ca sáng sớm.

  Mỗi lần fire tạo session mới, stub SKILL.md dẫn nó Read file quy trình trong `docs/`, có log + khoá idempotent (`state.py claim <pipeline>`) + mốc dự phòng.
- **Routine phải viết lệnh bằng ĐƯỜNG DẪN TUYỆT ĐỐI** (chốt 25/07/2026): `python3 /Users/Huy/Claude/diem-tin-the-gioi/scripts/<x>.py` và `git -C /Users/Huy/Claude/diem-tin-the-gioi ...`. **TUYỆT ĐỐI KHÔNG `cd repo && ...`** — harness bật prompt xin quyền riêng cho `cd` ("can execute untrusted hooks from the target directory"), routine chạy lúc Huy không có mặt sẽ treo giữa đường chờ bấm nút. Các script đều tự tìm repo root từ `__file__` nên không cần đứng trong repo. Allowlist ở `/Users/Huy/Claude/.claude/settings.local.json` phải là **pattern** (`Bash(git -C /path *)`, `Bash(python3 /path/scripts/*)`), không phải câu lệnh literal do bấm "Always allow" — literal chỉ khớp đúng một chuỗi, đổi một chữ là hỏi lại. **VÀ mọi lệnh Bash phải PHẲNG — không wrapper, không biến, không vòng lặp (25–26/07/2026, treo 3 lần):** hễ lệnh chứa hàm/brace (`cd() { echo "cd disabled"; };` — flag "expansion obfuscation"), biến shell/`$(...)` (`$NGAY`, `$f` — flag "simple_expansion"), `for ... done` hay heredoc là harness BỎ QUA allowlist và vẫn bật prompt, dù lệnh bên trong hợp lệ (vụ 26/07: `for f in ...; do grep .../$f.jsonl; done` treo, trong khi 2 dòng `grep <path đầy đủ>` viết rời thì khớp `Bash(grep *)` chạy thẳng). Chỉ dùng lệnh đơn / pipe / chuỗi `&&`, đối số điền giá trị thật: ngày giờ chạy `date` riêng rồi điền literal; lặp nhiều file → viết N lệnh rời hoặc gói vào `python3 -c`. "Không dùng cd" = đừng gọi `cd`, không phải vô hiệu hoá nó.
- **⚠️ ĐỪNG để tồn dư chưa commit trong repo — nó làm NGHẼN bước 1 của mọi phiên routine sau** (gặp thật
  sáng 27/07/2026): `git pull --rebase origin main` chết ngay với *"cannot pull with rebase: You have
  unstaged changes"*, phiên routine dừng ở dòng đầu tiên. Lúc đó `git fetch` cho thấy **0 commit mới** —
  tức pull vốn là no-op, phiên bị chặn bởi chính việc dở của phiên khác chứ không phải xung đột thật.
  Hai vế: (a) **phiên nào sửa file thì commit trước khi rời máy**, đừng để `index.html`/`scripts/*` treo
  ở trạng thái modified; (b) phiên routine gặp lỗi này thì **`git fetch` trước để biết có commit mới
  thật hay không** — không có thì cứ đi tiếp, **KHÔNG stash và KHÔNG commit hộ file lạ** (mục 14 quy tắc
  toàn cục: thấy việc dở của người khác thì báo, không tự quyết).
- **HẠN CHẾ phải biết**: scheduled task local **chỉ chạy khi app Claude đang mở**; app đóng lúc tới giờ thì nó chạy bù ở lần mở kế tiếp. Từ 26/07/2026 điều này ĐỠ nghiêm trọng vì mốc chính đã là GitHub Actions (chạy không cần máy) — máy tắt thì CI vẫn ra bản tin; local chỉ là lưới cuối khi CI trễ/chết/hết quota. Bản tin ra trễ bất thường → kiểm tra `state.py show` + `gh run list` trước khi đi truy bug.
- **Nhiều nơi cùng push vào `main`** (3 Action + routine quét). Cả 3 workflow đã có `pull --rebase` + retry 5 lần khi push bị từ chối; routine quét nếu push fail thì cũng `git pull --rebase origin main` rồi push lại.
- Việc quét thực tế (WebSearch/WebFetch/RSS) được giao cho các subagent chạy **model Sonnet** theo kiến trúc ở trên — session điều phối review + gộp kết quả, chạy script, commit/push. KHÔNG đọc `index.html` (172KB) trực tiếp — dùng `scripts/add_news.py`.
- **Bài học lần quét đầu 10/07/2026** (đã xử lý): tỷ lệ loại tin cao do (1) Haiku yếu → đã đổi Sonnet; (2) agent thiếu danh sách chống trùng đầy đủ chéo mục → đã bắt buộc nhúng nguyên khối `--recent-titles` cho mọi agent; (3) không có kiểm tra máy → đã thêm guardrail trong script; (4) WebFetch lỗi 403 hệ thống nên không tự verify link được — nếu sau này WebFetch ổn định, có thể thêm 1 pass verify `sourceUrl` bằng WebFetch trước khi publish (tùy chọn, tốn token).
- **Đã thử và KHÔNG khả thi**: dùng `curl` thuần trong Bash để tự kiểm tra link chết (`sourceUrl`) trước khi publish — môi trường chặn `curl`/kết nối HTTPS thô tới domain ngoài ở tầng network policy (chỉ tool WebFetch/WebSearch mới có đường truy cập web được duyệt riêng). Đừng thử lại `curl -I` để check link — sẽ luôn bị từ chối (403 ở tầng proxy). Nếu cần verify link, phải dùng WebFetch (tốn token hơn) — hiện KHÔNG bắt buộc làm bước này, dựa vào quy tắc "không chắc link thì bỏ" là chính.

---

## Nhật ký đầy đủ — vá `probe_sources.py` bỏ sót chặn vân tay TLS (30/07/2026)
Dời từ CLAUDE.md khi cắt bù trần phình 18/09/2026, giữ nguyên văn, không cắt chữ nào.

🔄 **ĐẢO LẠI 30/07/2026 — 13 trang THƯỢNG VIỆN chuyển từ `CI` sang `cả hai`.** Nhãn `CI` cũ dựa
trên phép đo bằng curl trần, mà curl trần thì bị chặn theo **vân tay TLS** chứ không phải theo IP: đã mở
đủ **13/13** trang bằng trình duyệt tại chính máy này, và `curl_cffi impersonate="chrome"` cũng trả 200
cho cả 13. Nay `harvest.py` tự đi bậc 2 nên local quét được luôn — đây là **nhóm 1 (điều trần + bỏ
phiếu)**, nhóm luôn thiếu tin nhất, nên phần chênh này đáng kể.
⚠️ Giữ `CI` cho `census.gov` và `occ.treas.gov`: hai trang này chặn **cả trình duyệt** tại máy local
(census trả trang Cloudflare *"Sorry, you have been blocked"*, occ drop im lặng hết 25 giây) — đó mới
đúng là chặn theo IP, và CI vẫn lấy được.

🔄 **ĐẢO LẠI LẦN HAI, 30/07/2026 — 06 TRANG QUÂN CHỦNG VÀO BẢNG. Trước đó chúng bị xếp "cả hai
chịu" và bị bỏ hoàn toàn.** Nguyên nhân gốc không nằm ở các trang đó mà ở **công cụ đo**:
`scripts/probe_sources.py` chỉ gọi **curl trần**, nên mọi trang chặn theo vân tay TLS đều bị nó chấm
`403` rồi ghi vào bảng thành nguồn chết. Vá công cụ (thêm bậc 2 `curl_cffi`) rồi đo lại từ CI, số
`403` tụt từ **31 xuống 6** và **27 nguồn** đọc được nhờ vân tay TLS — trong đó có cả 06 trang này.
Số đo CI 30/07 (run 30516868251): PACOM **228.361B** · JCS 74.037B · USCG 68.712B · CENTCOM 46.728B ·
Navy 114.720B · Marines 65.170B, tất cả 200 và thân không mang dấu hiệu chặn.
Giá trị: PACOM và Marines là nguồn **tầng 1** cho chủ đề 2 (Úc & Biển Đông) và chủ đề 5 (Pitch Black
Run) — hai chủ đề vẫn hay thiếu bài; CENTCOM là tầng 1 cho chủ đề 4 (Mỹ–Mali).

⚠️ **Vì sao Navy/Marines là `cả hai` mà PACOM/CENTCOM/JCS/USCG chỉ `CI`** — khác biệt nằm ở **DNS,
không phải ở WAF**: zone `.mil` đang lỗi DNSSEC nên `getaddrinfo` ở local trả `gaierror` cho
`pacom/centcom/jcs/news.uscg` (0/4 lượt), trong khi `navy.mil`/`marines.mil` vẫn phân giải được 4/4
(184.85.126.103 và 184.85.124.244, node Akamai trong hạ tầng FPT). Local đo được Navy **114.451B** và
Marines **65.170B** — riêng Marines khít từng byte với số đo CI, tức cùng một nội dung.
⚠️ **Nhánh DNS này CHẬP CHỜN theo thời điểm, đừng đọc nhãn `CI` thành "local vĩnh viễn không lấy
được".** Cùng lượt đo 30/07, `www.army.mil` cũng **0/4** dù bảng RSS ghi nó lấy được 43–45 item cùng
ngày; và một số đo trước đó trong ngày lấy được `pacom.mil` **228.363B** ngay tại local. Nhãn `CI` ở
đây là **hướng lệch an toàn**: harvest local bỏ qua chúng nên không tốn lượt curl để nhận `gaierror`,
còn CI thì luôn lấy được. DNS zone `.mil` khoẻ lại thì nâng lên `cả hai`, và phép đo để quyết là
`getaddrinfo`, không phải `dig`.


> Dời từ CLAUDE.md ngày 18/09/2026 (cắt bù mục 31 khi thêm nguồn Đối ngoại Mỹ/Biển Đông) — nội dung giữ NGUYÊN VĂN.

#### 📊 Kết quả dò TOÀN BỘ nguồn ở CẢ HAI môi trường (27/07/2026, `scripts/probe_sources.py`)
288 URL / 154 domain, dò từ máy Mac và từ GitHub runner (Mỹ), rồi so:
| | local (máy Huy) | CI (Mỹ) |
|---|---|---|
| RSS đọc được | 78 domain | 77 |
| HTML đọc được | 39 | **58** |
| 403 | 31 | **16** |

- **114 domain cả hai đọc được** — phần lớn bảng nguồn.
- **21 domain CHỈ CI đọc được** → local mất hẳn. Gồm **TOÀN BỘ uỷ ban THƯỢNG VIỆN** (armed-services,
  foreign, appropriations, intelligence, judiciary, banking, finance, budget, commerce, energy, hsgac,
  rules, agriculture, indian, jec, sbc + trang thông cáo chung) và census.gov, occ.treas.gov. Đây **đảo
  lại** ghi chú cũ "uỷ ban Thượng viện 403, chỉ WebSearch được" — sai vì chỉ đo ở local.
- **3 domain CHỈ local đọc được** (CI bị 403): `axios.com`, `flightglobal.com`, `rappler.com` → phiên CI
  sẽ hụt 3 nguồn này, bù bằng Google News/local.
- ~~**16 domain cả hai chịu**~~ → **CON SỐ NÀY SAI**, xem mục đo lại ngay dưới (danh sách cũ đã bỏ:
  nó dựng bằng curl trần nên phóng đại 403, và 06 trang quân chủng trong đó nay đã vào bảng HTML).

#### 🔄 ĐO LẠI 30/07/2026 BẰNG CÔNG CỤ ĐÃ VÁ — bảng số trên dựng bằng curl TRẦN nên phóng đại "403"
Toàn bộ ảnh chụp 27/07 ở trên đo bằng `curl` trần, tức nó **không phân biệt được nguồn bị chặn THẬT
với nguồn chỉ bị chặn vì công cụ đo** (Akamai/Cloudflare cắt theo dấu vân tay TLS). Sau khi
`probe_sources.py` được vá để đi bậc 2 bằng `curl_cffi`, đo lại từ CI (run 30516868251, 287 URL):

| | CI 30/07 — curl trần | CI 30/07 — có bậc 2 |
|---|---|---|
| RSS | 77 | **82** |
| HTML | 173 | **195** |
| **403** | **31** | **6** |
| LỖI | 6 | 4 |

**27 URL chỉ đọc được nhờ vân tay TLS**, trong đó có cả 06 trang quân chủng ở dòng gạch trên. `403`
còn lại chỉ 03 domain: `commerce.gov`, `eda.gov`, `flightglobal.com`.
⛔ **Nhóm "cả hai chịu" nay chỉ còn phần `.gov` chưa đo lại từ local** — 06 trang quân chủng đã RỜI
nhóm này và vào bảng "🕸️ TRANG HTML QUÉT TRỰC TIẾP". Đừng đọc lại danh sách gạch ngang ở trên như
danh sách còn hiệu lực.

⚠️ **Đọc số liệu dò cẩn thận:** dò 288 URL nhiều luồng dễ bị **rate-limit tạm** (`thehill.com` trả 429,
`thediplomat.com` trả 000 ở local dù vẫn chạy tốt). Nguồn đang dùng bỗng báo hỏng thì **kiểm lẻ một
lần** trước khi gạch tên. Từ 30/07 script tự đo LẠI LẺ, TUẦN TỰ mọi nguồn bị chấm hỏng rồi đánh dấu
`da_thu_2_lan` — vòng lẻ ở CI 30/07 cứu được 0/10, tức 10 nguồn đó hỏng thật.
Dò lại về sau: `python3 scripts/probe_sources.py --json /tmp/probe-local.json` (local) và workflow
`probe-sources.yml` (CI, ghi `docs/probe-ci.json`). **Cả hai nơi đều cần `curl_cffi`** — thiếu thì
script vẫn chạy nhưng KÊU ra danh sách domain chưa kết luận được, đừng bỏ qua dòng đó.

## Dời nguyên văn từ `CLAUDE.md` ngày 13/11/2026: commit do Actions đẩy không tự dựng lại trang (vá 21/08 và 26/08/2026)

⛔ **COMMIT DO ACTIONS ĐẨY KHÔNG TỰ DỰNG LẠI TRANG — đã vá 21/08/2026, đừng gỡ.** GitHub chặn
`GITHUB_TOKEN` kích hoạt workflow khác (chống vòng lặp), nên mọi commit `Cap nhat ban tin` của
`claude-scan-ci` **không** chạm tới `on: push` của `pages.yml`; trang chỉ được dựng lại khi máy
Mac tình cờ đẩy một commit sau đó. Sáng 21/08 không có commit local nào ⇒ bản tin 04:17 nạp đủ,
email đi đủ, sổ ghi đủ, canary im lặng, mà web vẫn phục vụ bản 01:24 — **hỏng mà không phát ra
tiếng nào**. Hai lớp vá: (i) `pages.yml` thêm nhánh `workflow_run` (nghe theo WORKFLOW nên không
dính rào) kèm `checkout ref: main` (bỏ dòng này là dựng lại đúng bản cũ, vì `workflow_run` mang
SHA lúc workflow gốc khởi động); (ii) `canary.py::kiem_web()` đo **bản người dùng đang thấy** —
sha1 kiểu git blob của `index.html` trên github.io so với bản trên `main`, lệch thì nhắn Telegram.
Bộ canh: `tests/test-canary-web-lech.py` — **10 ca (03 ca PHẢI KÊU) · `--tu-kiem` bắt 5/5 bản
hỏng**, đã nạp `BO_TEST` của `HeThong/khoe.py`. Dựng lại tay: `gh workflow run pages.yml`.

⛔ **`workflow_run` KHÔNG ĂN VỚI `claude-web-scan.yml` — vá 26/08/2026, đừng gỡ dòng kích
thẳng.** Đo `gh api .../pages.yml/runs` nhiều ngày: dựng lại qua `workflow_run` chỉ khớp giờ
`sync-baomoi`/`sync-preferences`, chưa từng khớp giờ phiên quét tin dù có tên trong danh sách
nghe — web đứng bản cũ tới khi workflow khác tình cờ chạy qua. Vá: `claude-web-scan.yml` (bước
"Kích email/push/morning") gọi thêm `gh workflow run pages.yml --ref main`, cùng cơ chế
`actions: write` đã dùng cho `notify-email.yml`. `workflow_run` giữ làm lưới dự phòng.

## Dời nguyên văn từ `CLAUDE.md` ngày 13/11/2026: trang đẩy lên Pages là bản đã cắt (21/08/2026)

⛔ **TRANG ĐẨY LÊN PAGES LÀ BẢN ĐÃ CẮT — `index.html` TRONG REPO VẪN ĐỦ KHO, ĐỪNG "DỌN".**
Từ 21/08/2026 `pages.yml` chạy `python3 scripts/cat_nhe_trang.py --tai-cho` ngay trước
`upload-pages-artifact`: index.html còn **lát đầu** (357.088 byte thô / 108.709 nén, bớt **80%**
so với 1.719.986 / 486.042), toàn bộ kho ra `data/kho.json` (1.515.777 byte) và trang tự nạp
bằng `loadKho()` sau khi đã hiện chữ. Lát đầu giữ 45 tin Mỹ · 30 tin thế giới · 15 tin X · 29
cuộc tập trận (bỏ `concepts`/`background`/`backgroundDoc`, giữ 01 item mới nhất mỗi cuộc); cà
phê, bản tuần, ngoại giao, tin bị loại để rỗng. Đo bằng `--kiem`.
- **Bước cắt CHỈ chạy trong runner, KHÔNG commit gì.** `main` giữ index.html đủ dữ liệu để 21
  script Python ghi vào như cũ — đó là lý do không phải sửa `add_news.py`, `harvest.py`, …
- ⛔ **CẤM chạy `--tai-cho` trên máy Mac rồi commit.** Bản cụt mất kho mà mọi script vẫn ghi vào
  đấy như thường, không lệnh nào báo lỗi. Hai rào: `.gitignore` chặn `/data/kho.json`, và ca 01
  của bộ test bắt cờ `_nhe` trong index.html của repo.
- ⛔ **`analyses` TUYỆT ĐỐI không vào `kho.json`.** Bài think-tank có kho riêng
  (`data/analyses.json`, tách 30/07/2026); hai lời gọi fetch chạy song song nên ghi đè là mục
  🏛️ Think-tank trống mà không có lỗi nào hiện ra. Chặn ở cả hai đầu: `KHONG_TACH` trong
  `cat_nhe_trang.py` và `if(k!=='analyses')` trong `loadKho()`.
- ⚠️ **`canary.py::kiem_web()` nay so bản web với bản DỰNG LẠI** (`ban_mong_doi()` gọi chính
  `cat_nhe()`), không so bytes thô của repo nữa — bỏ bước dựng khỏi `pages.yml` là canary kêu
  lệch **mọi ca**, kêu oan vài lần là thôi đọc.
- ⛔ **`sw.js` phải `ignoreSearch` cho request CÙNG GỐC — đừng gỡ.** `loadKho()` và
  `loadAnalyses()` gắn `?t=<mốc hiện tại>` để né cache, mà `caches.match` mặc định so cả chuỗi
  truy vấn ⇒ bản precache **không bao giờ khớp**, hàm rơi xuống trả `index.html`, `r.json()` ném
  lỗi và `catch` nuốt gọn. Đo 21/08/2026 trên bản đang chạy: `match('data/kho.json?t=999999')`
  trả undefined, thêm `ignoreSearch` thì trúng — tức precache offline đã **vô tác dụng từ
  30/07/2026**, mở offline mục 🏛️ Think-tank vẫn trống dù sw.js khai precache nó. Chỉ áp cho
  cùng gốc: chuỗi truy vấn của Supabase (`?select=cid,tags`) MANG NGHĨA.
- Bộ canh: `tests/test-cat-nhe-trang.py` — **17 ca · `--tu-kiem` bắt 20/20 bản hỏng + 02 phép tìm
  node**, đã nạp `BO_TEST` của `HeThong/khoe.py`. ⚠️ 02 ca chạy-thật gọi node: tìm theo PATH rồi lùi
  về `/opt/homebrew/bin/node` (vá 15/11/2026 — PATH của phiên Claude và LaunchAgent không có
  `/opt/homebrew/bin`, gọi `"node"` trần là 02 ca đỏ oan dù mã không đổi). Thiếu node hẳn thì ca ĐỎ.
- ⚖️ **Phép cân trang: `HeThong/khoe.py::trang_diemtin_phinh()`** (nạp 21/08/2026). Kích thước
  `index.html` trên đĩa KHÔNG nói gì về thứ người đọc tải, nên phép đo dựng lại đúng bản đã
  cắt rồi cân byte gzip của **lát đầu**: đo 01/01/2027 **99.398 / trần `TRAN_TRANG_DT_NEN` = 115.000** (hạ từ 125.000).
  Vượt trần ⇒ VÀNG; **bước cắt mất tác dụng ⇒ ĐỎ** — `cat_nhe()` trượt vẫn trả HTML hợp lệ nên
  `pages.yml` vẫn xanh và trang lại nặng 1,7 MB, không dấu hiệu nào. Trần là **ratchet, chỉ hạ**:
  nới lên quá 25% so với số đo hiện tại thì chính phép đo kêu VÀNG. 05 ca trong `khoe.py --tu-kiem`.
  ⚠️ KHÁC `canary.kiem_web()`, đừng gộp: canary hỏi *bản trên mạng có khớp bản dựng không*,
  phép cân này hỏi *bản dựng có còn gọn không*.

## Sửa bảng nguồn 25/12/2026 — số đo từng nguồn

Căn cứ: đợt đo 30 ngày (742 tin, 160 bài phân tích), rồi mở lại từng nguồn bằng chính `harvest.curl`
và bộ bóc của kho phân tích trước khi sửa. «Khớp» = số bài tự neo được vào 5 chủ đề bằng tiêu đề.

| Việc | Nguồn | Số đo 25/12/2026 |
|---|---|---|
| Bỏ | Aviation Week `aviationweek.com/rss.xml` | 10 bài, mới nhất 31/03/2026, có bài từ 2016 |
| Bỏ | Bộ Năng lượng `energy.gov/rss.xml` | 10 bài, mới nhất 10/06/2020 |
| Bỏ | Bruegel `bruegel.org/rss.xml` (bảng viện) | 10 mục lịch hội thảo, mới nhất 19/08, 0 bài trong kho |
| Bỏ | SPF USA `/publications/feed/` (bảng viện) | trả trang chủ, 0 bài; curl thường nhận thân rỗng |
| GIỮ | ISEAS `/category/articles-commentaries/feed/` | sống, 10 bài, mới nhất 23/12; bộ bóc hỏng vì trang chèn khối script và style trước `<?xml`, đã vá `parse_feed` |
| GIỮ | MP-IDSA `idsa.in` | không phân giải được từ Mac và từ máy chủ tên miền Cloudflare, nhưng Wayback lưu mã 200 ngày 20/12, kho có 05 bài trong 30 ngày qua CI |
| Đổi | Uỷ ban Đối ngoại Hạ viện: `/rss.xml` → trang `/news/press-releases` | luồng cũ mới nhất 12/03/2025; trang mới 10 liên kết, mới nhất 21/12, khớp 0/10 |
| Đổi | Uỷ ban Tình báo Hạ viện: `/news/` → `/feed/` | 10 bài, mới nhất 22/12 |
| Đổi | Uỷ ban An ninh Nội địa Hạ viện: `/news/` → `/feed/` | 10 bài, mới nhất 22/12 |
| Đổi | Uỷ ban Thuế vụ Hạ viện: `/news/` → `/feed/` | 10 bài, mới nhất 23/12 |
| Đổi | SAIIA: `/research/feed/` → `/feed/` | 30 bài, mới nhất 18/12 |
| Thêm | Breaking Defense mục Quốc hội | 15 bài, khớp 1/15 nên gán cứng Nội bộ Mỹ |
| Thêm | The Hill Thượng viện · Hạ viện | 15 + 15 bài, trùng nhau 6, khớp 0/15 và 1/15; trộn chuyện đời tư nên KHÔNG gán cứng |
| Thêm | Lầu Năm Góc, tin bài (ContentType=1) | 20 bài, không trùng bài nào với luồng thông cáo ContentType=9, khớp 1/20 |
| Thêm | Euractiv | 100 bài, khớp 4/100; mọi liên kết nay trỏ về `rapporteur.com` |
| Thêm | Al-Monitor | 20 bài, khớp 1/20 (S-400 sang Indonesia) |
| Thêm | Kyiv Independent | 15 bài, khớp 0/15 |

⚠️ **Ba nguồn cuối nằm NGOÀI 5 chủ đề đang quét** (Huy đã bỏ «các vùng thế giới khác» khỏi phạm vi), nên
gần như không góp tin nào. Sau 30 ngày mà vẫn 0 tin thì gỡ, đừng gán cứng chủ đề cho chúng.
⚠️ **Bài học của ISEAS:** đếm bằng bộ bóc của `harvest.py` rồi kết luận cho nguồn thuộc kho phân tích là
đo sai công cụ. Thấy 0 bài mà thân dài hàng trăm KB thì đếm chuỗi `<item` trong thân trước khi gạch tên.

### Dời nguyên văn từ `CLAUDE.md` ngày 25/12/2026

⚠️ SMH đã có sẵn trong bảng 18/09 dùng `/rss/national.xml` — đối chiếu nội dung thật 21/09
thì đó gần như toàn tin trong nước (tai nạn xe buýt, cá mập cắn người), 0% chạm chủ đề. Hai
dòng mới KHÔNG thay dòng cũ mà bù hai lát cắt đang thiếu: `politics/federal.xml` (chính
trường liên bang, bắt trúng loại tin hợp chủ đề — ví dụ thật 21/09: *"Albanese takes AI
fight to UN as Australia launches Security Council bid"*) và `world.xml` (đối ngoại/địa
chính trị qua lăng kính Úc, ví dụ cùng ngày: *"The UN is an abject failure at stopping war.
Could Australia help it escape Trump's America?"*). Ba masthead cùng mạng Nine — The Age,
Brisbane Times, WAtoday — dùng `world.xml` **trùng 100% nội dung** với SMH (đã đối chiếu
tiêu đề từng bài) nên KHÔNG thêm, tránh nạp trùng vô ích.

## Cảnh báo lượt quét tốn quá nhiều token (27/12/2026)
Bước «Đo mức tiêu thụ của phiên quét» cuối `claude-web-scan.yml` nhắn Telegram riêng cho người vận hành khi một lượt tốn trên 8 triệu token quy đổi, đếm mỗi lần trả lời một lượt (`do_token_phien.py::NGUONG_BAO`, đổi ngày 30/12/2026). Mốc so sánh: 03 lượt 04:00 ngày 28-30/12/2026 tốn 3,0-3,5 triệu (kiểu cũ 10,6-12,1 triệu). ⚠ Kiểu cũ cộng mọi dòng bản ghi trong khi một lần trả lời nằm trên nhiều dòng, nên số phồng khoảng 2 đến 5 lần và mức phồng đổi theo ngày; các con số token quy đổi ghi trước 28/12/2026 đều tính kiểu này, đừng so thẳng với số mới. Từ 28/12/2026 dòng `quy_doi` cộng theo `message.id`, số kiểu cũ còn ở `quy_doi_cu` (chỉ để so ngày trước), và log có bảng TỪNG PHIÊN: việc, model, token, lượt gọi, ngữ cảnh lớn nhất, công cụ dùng, trang mở hỏng. Repo công khai nên bảng chỉ in số và nhãn trong danh sách cố định. Bước này chạy sau khi bản tin đã đi, luôn thoát mã 0 và có `continue-on-error`, nên hỏng cũng không chạm bản tin. Bộ canh `tests/test-do-token-phien.py` (21 ca, 17 bản hỏng).

## Nhịp tim và ghi log không được làm bản tin đè dữ liệu máy khác (từ 29/12/2026)

`ghi_so_push.day_len_remote` (nhịp tim, log ngày, sổ đã gửi đều đi qua) chỉ dời HEAD lên đỉnh remote khi working tree đã mang đủ phần remote vừa đổi: file chưa ai sửa thì lấy bản mới, sửa khác chỗ thì gộp, nhật ký thì giữ dòng hai bên. `index.html`, `data/`, `logs/` mà hai bên đụng cùng chỗ, hoặc máy còn commit chưa đẩy, thì HEAD đứng yên, in `MAY CHU MOI HON BAN DANG SUA` và nhịp tim vẫn lên bằng commit dựng riêng; lần push sau của lô tin bị từ chối ra mặt. Sự cố gốc: 28/12/2026 04:14, commit `f99e94b0` xoá sự kiện của `cf56fbd3` mà push vẫn trơn. Bộ canh: `tests/test-ghi-log-push.py` ca 10-13, `tests/test-beat-push.py` ca 18.
