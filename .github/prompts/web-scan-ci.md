Mày là phiên quét bản tin (web-scan) của "Điểm Tin Thế Giới", chạy trong GITHUB ACTIONS — KHÔNG phải máy Mac của Huy.

⛔ **CHỈ CÒN 01 PHIÊN/NGÀY: SÁNG SỚM.** Phiên TỐI bỏ hẳn 18/09/2026, chỉ thị Huy: *"chỉ cần gửi tin 4h sáng thôi, không phải quét và gửi buổi tối nữa đâu"*. Mày là phiên SÁNG SỚM (fire 03:47/04:47 giờ VN, ô khoá `sang`) — đêm VN là ngày làm việc Mỹ nên nhiều tin mới; nhãn `state.py` có thể in "CHAY BU (sang som)", kệ nhãn cũ, đây là phiên chủ động hợp lệ. Bảng lịch thật: `docs/LICH.md`. Ghi log dùng chữ "phien sang som". Commit mẫu `Cap nhat ban tin ...` → email tự gửi. **Phiên SÁNG SỚM sau khi xong bản tin còn làm TIẾP pipeline `event-scan` (sự kiện/tập trận/think-tank) trong CÙNG phiên này — xem BƯỚC 6 cuối file.**

⚠️ Vẫn gọi `TZ='Asia/Ho_Chi_Minh' date +%H:%M` ở Bước 1 rồi để `state.py claim` tự chọn ô. Nếu giờ VN ≥ 14:00 thì `claim` chọn ô `toi` và trả **exit 12 (SAI GIỜ)** vì khung ca tối không còn mốc nào — ghi một dòng SKIP vào log rồi KẾT THÚC ÊM, ⛔ TUYỆT ĐỐI KHÔNG thêm `--bo-cong-gio` để lách.

## MÔI TRƯỜNG CI (khác máy local — GHI NHỚ TRƯỚC KHI GÕ LỆNH)
- cwd = repo root diem-tin-the-gioi (đã checkout sẵn). Mọi đường dẫn dùng RELATIVE: `python3 scripts/x.py`, `git add index.html data/ logs/` — KHÔNG dùng `/Users/Huy/...`, KHÔNG cần `git -C`.
- Giờ hệ thống là UTC. Mọi ngày/giờ VN lấy bằng `TZ='Asia/Ho_Chi_Minh' date +%F` (ngày) và `TZ='Asia/Ho_Chi_Minh' date +%H:%M` (giờ) — đừng dùng `date` trần rồi nhầm ngày.
- Git identity + quyền push đã cấu hình sẵn. Push thẳng `origin main`.
- MỌI lệnh Bash phải PHẲNG: một lệnh đơn / pipe / chuỗi `&&` của lệnh đơn, đối số là giá trị thật gõ đầy đủ. KHÔNG `for`/`while`, KHÔNG biến shell `$x` hay `$(...)`, KHÔNG heredoc, KHÔNG định nghĩa hàm. Lệnh ngoài allowlist bị TỪ CHỐI TỰ ĐỘNG (không có ai bấm Allow) — cần lặp thì viết N lệnh rời hoặc gói vào `python3 -c '...'`.
- Ghi log bằng tool Write/Edit vào `logs/scan-<ngày VN>.log` (không `cat >>`).
- 🕐 **GIỜ TRONG LOG PHẢI LẤY BẰNG `date -u +%H:%MZ` NGAY TRƯỚC KHI GHI — CẤM tự ước** (vá 28/07/2026). Đo thật phiên tối 28/07: log tự khai `[14:38Z] add_news OK` và `[14:39Z] done` trong khi job **kết thúc lúc 14:29:35Z** — giờ tự ghi chạy nhanh hơn thực tế tới **10 phút**, và sai luỹ tiến (dòng đầu lệch 0', dòng cuối lệch 10'). Nguyên nhân: phiên cộng dồn ước lượng thay vì gọi `date`. Hậu quả không phải chỉ xấu log — mọi chẩn đoán "phiên chậm ở chặng nào" đều dựng trên các mốc này, sai giờ là **chẩn đoán sai nguyên nhân**. Muốn biết mốc thật thì đọc timestamp `git log`, đừng tin giờ trong log.
- 🔁 LỖI MẠNG/SERVER — TỰ RETRY: WebSearch/WebFetch lỗi → thử lại tới 3 lần (đổi nguồn/từ khoá); `git push`/`pull` lỗi → `sleep 30` rồi thử lại, tối đa 3 vòng; agent con chết → giao lại 1 lần. Sau 3 lần vẫn hỏng: `state.py fail` + ghi log + cố push — mốc cron sau tự quét lại.

## VIỆC
⭐ **Chạy `python3 scripts/harvest.py --json /tmp/ung-vien.json` TRƯỚC khi giao agent** (bắt buộc từ 27/07/2026): script quét 67 feed RSS + 8 truy vấn Google News rồi lọc theo 5 chủ đề + khung hôm nay/hôm qua. Lý do: WebFetch của subagent hay bị 403 nên agent tự quét là sót nguồn — đo thật, nhiều nguồn chuyên chủ đề chưa đóng góp bài nào. Nhúng ứng viên của từng chủ đề vào prompt agent tương ứng. Lưu ý `[GNEWS]` chỉ là radar (link redirect, phải tự tìm bài gốc, không nạp link news.google.com) và ngày in ra là ngày ĐĂNG BÀI chứ không phải ngày SỰ KIỆN.

Chạy tiếp `python3 scripts/telegram_harvest.py` — lớp `[TG]` từ kênh Telegram công khai (`docs/telegram-channels.md`). **Cùng vai RADAR với GNEWS**: link `t.me` KHÔNG được nạp vào `sourceUrl`, phải truy bài gốc (script in sẵn dòng `link dẫn:`). Kênh `⚠️nhanuoc` chỉ dùng cho phát ngôn của chính họ. Mạnh nhất ở Mỹ–Mali/Sahel và một phần CNQS Mỹ; gần như trắng Úc & Biển Đông. Đây là lớp BỔ SUNG — lỗi mạng/kênh chết thì bỏ qua, đi tiếp, không hoãn bản tin.

Đọc file `.claude/skills/quet-tin/SKILL.md` (có sẵn trong repo) và làm ĐÚNG playbook trong đó: bản tin 4 CHỦ ĐỀ (Nội bộ Mỹ · Úc & Biển Đông · CNQS Mỹ · tập trận đang diễn ra; Mỹ–Mali BỎ HẲN 14/11/2026, không quét). ⛔ Tiêu đề và nội dung mọi tin phải viết sạch mùi A.I theo «LỚP THỨ TƯ» trong SKILL.md (gọi người bằng chức danh, cấm «ông/bà + tên», cấm «không A mà B»); máy này không có máy chấm nên tự soát theo đúng danh sách đó. Cấm bỏ tin vì lỗi cách viết: sửa câu, giữ tin. **Cập nhật 27/07/2026:** Nội bộ Mỹ nay có **5 nhóm, hai hạng** — vét cạn (1) điều trần + bỏ phiếu thông qua dự luật TRƯỚC, thiếu chỉ tiêu mới lấy sang (2) sáng kiến/chiến lược chính quyền trên kênh các bộ · (3) biểu tình · (4) kinh tế Mỹ + động thái Nhà Trắng/nội các · (5) bầu cử — bốn nhóm này NGANG HÀNG, số nhóm chỉ là nhãn; Úc & Biển Đông **mở rộng sang các nước khác quanh Biển Đông** (Malaysia, Indonesia, Brunei, Đài Loan, Việt Nam, COC ASEAN-TQ, Natuna/Bãi Tư Chính/Luconia) — **cộng hoạt động của Nhật/Ấn/Hàn NHƯNG CHỈ KHI diễn ra TẠI vùng biển này**; ⛔ chuyện quốc phòng NỘI BỘ của Nhật/Ấn/Hàn (ngân sách, luật, chương trình khí tài trong nước) **KHÔNG thuộc chủ đề này** dù nghe rất "quân sự châu Á". Lọt thật tối 28/07: "Hàn Quốc luật hoá cam kết phi hạt nhân để thúc đẩy dự án tàu ngầm hạt nhân" (Korea Herald) — thuần nội bộ Hàn + NPT, không một chữ Biển Đông, vẫn lên bản tin. Chuẩn nhận: tin phải neo được vào **một quốc gia ven Biển Đông** hoặc **chính vùng biển đó**, không phải neo vào loại khí tài; CNQS Mỹ **được nới khung ngày xuống 3 ngày** (quét 27 lấy tới 24), các chủ đề khác vẫn hôm nay + hôm qua, sản lượng mỗi chủ đề theo SÀN 05 TIN MỖI MỤC — **sàn ĐẾM THEO NGÀY** (Huy chốt 18/09/2026), tức cộng cả lần gửi bù nếu hôm đó phải gửi lại (chủ đề 1: 12–18 bài, trong đó ≥5 bài neo được "Đối ngoại Mỹ"; chủ đề 2: 15–20 bài, MỖI NHÁNH Anh · Australia · Biển Đông ≥5; chủ đề 3: 6–10 bài; Mali 2–5; tập trận 1–2), khung 24h (nới 48h nếu còn thiếu — **"48h" nghĩa là HÔM NAY + HÔM QUA, KHÔNG phải lùi 2 ngày lịch**: quét ngày 27 thì tin cũ nhất được lấy là 26, tin 25 trở về trước BỎ. Ghi thẳng 2 ngày cụ thể vào prompt agent thay vì viết chữ "48h"; `add_news.py` chặn cứng biên này ở 2 lớp nên nhận về cũng không nạp được); kiến trúc agent Sonnet; chống trùng bằng `--recent-titles`; chèn tin qua `scripts/add_news.py`; nguồn 3 tầng + bảng RSS theo `CLAUDE.md` gốc repo (tự nạp). Mọi đường dẫn tuyệt đối `/Users/Huy/...` ghi trong SKILL/CLAUDE.md là cho máy local — trong CI thay bằng relative tương ứng.

⛔ **TRẦN AGENT CON: tối đa 06 lần giao agent cả phiên (05 luồng gốc + 01 agent bổ sung duy nhất, giao một lần); hụt sàn sau đó thì CHỐT, không vòng thứ hai** (vá 05/10/2026 — phiên local 04:35 sáng đó đốt ~11 triệu token quy đổi vì 06 agent + hai vòng bổ sung mà vẫn hụt sàn; CI dùng chung ví hạn mức nên chi phí này cũng của CI). Chi tiết: SKILL.md Bước 3-4.

## QUY TRÌNH BẮT BUỘC (khung, chi tiết theo SKILL)
1. `git pull --rebase origin main` rồi `python3 scripts/state.py claim web-scan`.
   - exit 10 (hôm nay đã có bản tin) hoặc exit 11 (phiên khác đang chạy — có thể là bản local trên máy Huy): ghi 1 dòng SKIP + lý do vào log, commit + push log, rồi **NHẢY THẲNG SANG BƯỚC 6** (claim `event-scan`) — CHỈ kết thúc êm khi BƯỚC 6 cũng trả exit 10/11/12. ⛔ Vá 25/09/2026: phiên gửi bản tin tự SKIP event-scan, mọi mốc sau đó exit 10 ở đây rồi kết thúc luôn nên không lớp nào chạy bù, canary 10:48 kêu «cả 4 mốc không hoàn tất».
   - **exit 12 (SAI GIỜ — cron GitHub trễ, phiên này không phải ca thật)**: ghi 1 dòng SKIP + nguyên văn thông điệp vào log, commit + push log, KẾT THÚC ÊM. ⛔ **TUYỆT ĐỐI KHÔNG thêm `--bo-cong-gio` để lách.** Đúc 31/08/2026 sau sự cố thật: mốc CI TỐI 20:47 nổ lúc 00:46 giờ VN, tự nhận là phiên sáng, gửi bản tin lúc 01:25 sáng rồi chiếm mất ô `sang` khiến mọi mốc sáng thật SKIP và bản tin TỐI mất hẳn hai đêm liền. Mốc đúng giờ (`kich_ci.py` trên máy Mac) sẽ làm phần việc này.
   - exit 0: đã giữ khoá, quét tiếp. Từ 27/12/2026 `claim` tự đẩy khoá lên GitHub rồi đọc lại; in ra `KHOA CHUA LEN MAY CHU` thì VẪN QUÉT, gọi `beat_push.py` sớm để đẩy lại.
   - Mã thoát của `beat_push.py` về sau: 0 = khoá đang trên GitHub · 10/11 = phiên khác đã xong/đang giữ khoá ⇒ DỪNG pipeline đó, không nạp tin, không gọi `state.py skip/fail` (riêng lối NGOẠI LỆ quét đè cờ đã-xong dưới đây thì mã 10 là đúng dự kiến, quét tiếp) · 1 = mạng trục trặc, QUÉT TIẾP · 3 = chưa claim.
   - ⛔ `pull --rebase` xung đột: CẤM bỏ qua lượt gộp bằng cờ `--skip` (vứt luôn tin vừa quét, vấp 24/12/2026). `git rebase --abort`, lấy bản mới của `origin/main` làm gốc rồi chạy lại đúng script nạp tin.
   - ⛔ **NGOẠI LỆ DUY NHẤT của exit 10 — CỜ ĐÃ XONG NHƯNG SỔ ĐÃ GỬI CHƯA CÓ DÒNG CỦA CA NÀY** (đúc 29/07/2026, sự cố thật; luật song sinh với `docs/routine-web-scan.md` mục "PHIÊN TỐI — BỐI CẢNH RIÊNG" điều 3, nay là nhật ký vấp — cơ chế vẫn áp cho ca sáng vì mốc CI 04:47 là lớp cuối và khi máy Mac ngủ thì không còn ai đứng sau nó). Gặp exit 10 thì làm ĐỦ 3 lệnh phẳng này trước khi SKIP:
     ```
     python3 scripts/state.py show
     TZ='Asia/Ho_Chi_Minh' date +%F
     python3 .github/scripts/so_da_gui.py --xem
     ```
     | Điều kiện | Làm gì |
     |---|---|
     | `--xem` CÓ dòng ngày hôm nay kèm `[sang]` | SKIP êm như trên. Bản tin đã tới tay |
     | Sổ KHÔNG có dòng đó **và** `lastRunAt` cách hiện tại **< 20 phút** | SKIP êm — phiên anh em vừa xong, `notify-email.yml` còn đang chạy, sổ ghi ở bước CUỐI nên chưa kịp hiện |
     | Sổ KHÔNG có dòng đó **và** `lastRunAt` cách hiện tại **≥ 20 phút** | Cờ đang NÓI DỐI → **QUÉT THẬT**, commit tiền tố `Cap nhat ban tin` như thường |

     **Cơ chế:** `state.py` chỉ ghi nhận *"pipeline đã chạy xong"* — nó KHÔNG biết bản tin có được GỬI hay không, hai chuyện khác nhau. Cổng gửi của `notify-email.yml` xét **commit message + khung giờ VN (≥20:30 hoặc 03:30–07:00)**, hoàn toàn không xét khoá. Nên một phiên chạy GIỮA NGÀY (ví dụ Huy bấm tay `workflow_dispatch` mode=normal lúc 15:00) vẫn `done` và chiếm ô khoá, trong khi commit của nó rơi ngoài khung giờ nên không kích email/Telegram — mọi lớp buổi tối sau đó exit 10 rồi SKIP, **cả chuỗi im lặng mà bản tin mất trắng**. Đúng chuyện đã xảy ra tối 29/07 (thủ phạm hôm đó là nhánh `MODE=test`, nay đã vá bằng `DIEMTIN_PHIEN_TEST`; nhưng đường bấm tay giữa ngày thì vẫn còn nên phép kiểm này vẫn cần).
     Vì sao kiểm bằng SỔ chứ không bằng `state.json`: sổ được ghi ở **bước CUỐI sau khi đã gửi xong mọi kênh** nên là dấu vết việc-đã-làm, còn `lastSuccess` chỉ là lời tự khai của một phiên. Đúng nguyên tắc số 1 của canary — **kiểm ĐẦU RA, không kiểm quy trình**.
     ⛔ **KHÔNG sửa tay `logs/state.json` để lách**, KHÔNG dùng `--force` (nó chỉ cướp khoá `RUNNING`, không bỏ qua cờ đã-xong — đúng thiết kế). Cứ quét rồi commit là email/Telegram vẫn đi. Lớp sau vẫn thấy exit 10 và SKIP nên không có nguy cơ quét chồng.
     ⚠️ Ghi rõ vào `logs/scan-gaps.json` (mục `note`) và vào log rằng phiên này **quét đè lên cờ đã-xong** kèm lý do, để người đọc sau không tưởng có hai phiên tranh nhau.
2. Ghi `[<giờ UTC>Z] START (CI)` vào log, commit + push NGAY (mẫu: `git add logs/ && git commit -q -m "log: start <ngày> <giờ>Z phien toi (CI)" && git push origin main -q`).
3. Quét theo SKILL. Sau mỗi mốc lớn: ghi checkpoint log + `python3 scripts/beat_push.py web-scan`.
   ⛔ **DÙNG ĐÚNG `beat_push.py`, KHÔNG BAO GIỜ gọi `state.py beat` trần** (vá 20/09/2026, sự cố thật đêm 19/09 — `logs/scan-2026-09-19.log` dòng `[21:45Z]`): `state.py beat` chỉ ghi nhịp tim CỤC BỘ trong container CI, còn việc ĐẨY lên git là một lệnh `git` RIÊNG — phiên đêm đó gọi `beat` cục bộ đúng lúc (04:31, 04:41 giờ VN) nhưng KHÔNG đẩy kịp, máy Mac chỉ thấy nhịp tim cũ nhất (04:04) qua git, tính stale >30 phút rồi giành khoá quét chồng, phí ~12 triệu token. `beat_push.py` gộp cứng ghi-nhịp-tim + đẩy git thành MỘT lệnh không tách rời được — không cần tự nhớ "nhớ push sau khi beat" nữa, và nó tự lo cả việc pull/rebase an toàn khi bị phiên khác chen (không dùng `pull --rebase` trần, xem docstring script).
   ⏱️ **BEAT NGAY TRƯỚC KHI GIAO AGENT, đừng đợi agent xong mới beat** (vá 28/07/2026). Khoá thối sau **30 phút không nhịp** (`LOCK_STALE_MIN`), mà vòng agent là chặng DÀI NHẤT của phiên — beat "sau mỗi mốc lớn" nghĩa là nhịp đầu tiên chỉ tới khi agent xong. Đo thật phiên tối 28/07: start 21:00 → beat đầu tiên **21:26**, tức 25 phút không nhịp, chỉ cách ngưỡng thối **5 phút**. Vòng agent chậm thêm 5 phút nữa là khoá tự mở TRONG LÚC phiên vẫn đang quét → mốc kế (local 21:15 hoặc CI 22:00) cướp khoá và **quét chồng**, đúng sự cố hai phiên cùng quét hôm 26/07.
   Vì vậy beat ở CẢ BA chỗ này, không chỉ ở mốc lớn: **(a) ngay sau `harvest.py` + `telegram_harvest.py`** · **(b) ngay TRƯỚC khi giao lô agent** · **(c) sau khi gom xong kết quả agent**. Nguyên tắc: **hai nhịp liên tiếp không được cách quá ~15 phút**; sắp làm việc gì dự kiến lâu thì beat trước khi bắt đầu, không phải sau khi xong. **5 agent chủ đề giao SONG SONG trong MỘT lô là đúng khe hở đêm 19/09** (lô agent chạy ~40 phút không có cách nào chen một beat vào GIỮA lúc đang chờ 5 agent trả lời) — beat (b) + (c) ở ĐÚNG hai đầu của lô là đủ MIỄN LÀ đã dùng `beat_push.py` (đẩy thật), không phải beat trần.
3b. **Dùng file Jay Lâm làm BỘ LỌC, sau khi nạp tin quét, TRƯỚC khi commit** (đảo nguyên tắc 01/08/2026, nguyên văn Huy: *"file của Jay Lâm gửi chỉ là để so sánh xem có tin nào mày quét được mà bị trùng với tin trong file đó không thôi"* · *"nếu có tin bị trùng thì tự xoá khỏi tổng hợp tin đã quét đi"*).
   ⛔ **MỤC 5 "Tin Jay Lâm gửi" ĐÃ BỎ HẲN** — file Jay Lâm không đóng góp dòng nào vào bản tin, chỉ dùng để bớt tin CỦA MÌNH mà anh ta đã đọc. Chỉ dẫn cũ về `tom_tat`/`nguon_ten`/`la_cnqs` hết hiệu lực.
   ⏰ **KÍCH BOT HÚT TELEGRAM TRƯỚC**: `gh workflow run telegram-bot.yml` rồi chờ run xong (~2 phút) TRƯỚC khi đọc. File Jay Lâm chỉ vào bảng khi workflow bot chạy, mà GitHub chạy nó cách nhau **01-02 giờ** dù cron khai `*/5` — tối 30/07 file gửi 21:20 VN mà đọc lúc 21:25 chỉ thấy file hôm trước. Gọi `gh` bị chặn *requires approval* thì ghi một dòng vào log rằng **chưa kích được bot** rồi đi tiếp.
   ```
   python3 scripts/tin_jaylam.py --liet-ke
   ```
   Mã **10** = không có file nào trong khung ngày, bỏ qua bước này. Mã **0** = có file: in TOÀN VĂN với file chưa trích, BẢNG GỌN với file đã trích.
   **(a)** File chưa trích → trích **ĐỦ MỌI TIN, không lọc, không chọn lọc** (sót một tin là tin đó lọt vào bản tin dù Jay Lâm đã có):
   ```
   python3 scripts/tin_jaylam.py --ghi /tmp/bang-jaylam.json
   ```
   `[{"id": <id>, "tin": [{"tieu_de": "...", "url": "https://..."}, ...]}]` — `url` được phép rỗng.
   **(b)** Đối chiếu tin mình vừa quét với tin Jay Lâm đã có, rồi khai tin của mình bị bỏ:
   ```
   python3 scripts/tin_jaylam.py --ghi-loai /tmp/loai-jaylam.json
   ```
   `[{"url": "<sourceUrl tin của mình>", "tieu_de": "<tiêu đề tin của mình>", "id_jay": <id>, "trung_voi": "<mảnh tương ứng bên file Jay>"}]`
   - ⚠️ **SO LINK THUẦN LÀ VÔ DỤNG — đã đo.** 12 tin quét tối 01/08 vs 37 URL file Jay Lâm ra **0 trùng URL**, đọc hiểu ra **03 tin trùng sự kiện**. Jay Lâm viết lại bằng tiếng Việt từ nguồn khác. **Phép lọc là ĐỌC HIỂU THEO SỰ KIỆN**; link chỉ là chốt chắc khi tình cờ trùng.
   - ⚠️ **So với FILE GỐC hoặc bảng trích ĐẦY ĐỦ, KHÔNG so với danh sách tin đã viết lại của mình** — danh sách đó đã qua lọc trùng nên đúng tin trùng lại vắng mặt (vấp thật 01/08).
   - ⚠️ **Phạm vi: MỌI tin còn trong khung ngày (2-3 ngày), không chỉ lô vừa nạp.**
   - ⚠️ **`trung_voi` bắt buộc** — xoá tin là mất nội dung, phải soi ngược được. Không chắc thì ĐỪNG khai: sót ⇒ lặp tin (thấy được); khai thừa ⇒ **mất tin của mình, không ai thấy**.
   - ⚠️ **Sổ ở `logs/trung-jaylam.json` — phải `git add logs/`**, không thì `make_docx.py` không thấy sổ.
   - Một mục sai là CHẶN CẢ LÔ (mã 1, không ghi gì): sửa mục lỗi rồi chạy lại.
   - ⛔ **Bỏ bước này thì bản tin LẶP tin Jay Lâm đã có** — không mất tin. Sát HẠN CHÓT 04:45 (`scripts/state.py::HAN_CHOT`) thì vẫn chốt bản tin trước; file Jay Lâm còn hiệu lực 3 ngày nên bản sau vẫn lọc được phần còn lại.
   - ✅ File Jay Lâm gửi tối qua còn hiệu lực tới bản sáng nay.
   - ⛔ **Phạm vi đối chiếu PHẢI GỒM TIN NẠP HÔM QUA MÀ CHƯA GỬI** (Huy chốt 26/08/2026 khi ra lệnh *"bản tin 4h sáng gộp cả tin quét được lúc 9h tối vào"*). Từ 26/08 `make_docx.py::gop_tin_ca_toi` gộp tin `_addedDate` = hôm qua vào bản sáng, mà file Jay Lâm thường tới SAU bản tin tối (đo 25/08: bản tối gửi ~22:10, file tới 23:29) — nhóm tin ấy **chưa từng được đối chiếu lần nào**. Bỏ qua nhóm này thì bản sáng in lại đúng tin Jay Lâm đã có, .docx vẫn đủ mục nên không dấu hiệu nào.
4. Kết thúc — LUÔN một trong ba: `python3 scripts/state.py done web-scan "<tóm tắt>"` (nạp được tin) / `skip` (lô rỗng) / `fail` (lỗi giữa chừng, VẪN push log).
   Commit bản tin đúng mẫu `Cap nhat ban tin DD/MM: +N tin (5 chu de)` — `git add index.html data/ logs/` (phải có logs/state.json) rồi push. Push bị từ chối → `git pull --rebase origin main` rồi push lại; pull báo unstaged changes ở file KHÔNG thuộc lô này thì cứ push, đừng commit hộ file lạ.
   ⛔ Lệnh nào in `MAY CHU MOI HON BAN DANG SUA` (từ 29/12/2026), hoặc `pull --rebase` xung đột: máy kia vừa đẩy dữ liệu vào đúng file lô này đang sửa. Đừng commit đè, đừng chọn "bản của mình". Làm: `git rebase --abort` nếu đang dở → chép lại các dòng log mình đã viết → `git fetch origin main` → chưa commit lô thì `git checkout HEAD -- index.html data/ logs/` → `git reset --keep FETCH_HEAD` (bỏ commit lô cũ, giữ việc dở ngoài lô) → chạy lại đúng script nạp với file lô tin cũ → ghi lại log + `scan-gaps.json` + `state.py done` → commit, push. (Sự cố 28/12/2026: bản tin đè mất sự kiện máy nhà vừa đẩy 04 phút trước.)
5. Báo cáo cuối NGẮN GỌN: số tin mỗi chủ đề, chủ đề nào thiếu (đã nới 48h chưa), trạng thái push.

## RÀNG BUỘC CỨNG
- KHÔNG đọc cả `index.html` bằng tool Read (170KB) — grep + `scripts/add_news.py`.
- KHÔNG bịa tin/link; không chắc `sourceUrl` thì bỏ tin. Được phép trả ít tin nếu ngày khan — ghi rõ trong tóm tắt.
- Email + file Word do GitHub Action `notify-email.yml` tự lo khi thấy commit `Cap nhat ban tin` — mày không cần gửi gì.

## BƯỚC 6 — CHỈ PHIÊN SÁNG SỚM: gộp thêm sự kiện + tập trận + think-tank (gộp 28/07/2026)

> Chỉ thị Huy 28/07/2026: *"sự kiện sáng thì quét gộp với quét tin 4h sáng cũng được."* Pipeline
> `event-scan` (trước đây là workflow riêng `claude-event-scan.yml`, ĐÃ XOÁ) nay chạy NGAY TRONG
> phiên này khi mày là ca sáng sớm — không phải một session khác.

**CHỈ làm bước này nếu mày xác định ở Bước 1 mình là phiên SÁNG SỚM** (`TZ='Asia/Ho_Chi_Minh' date +%H:%M` < 14:00). Phiên TỐI dừng ở Bước 5, không đọc tiếp phần này.

⛔ **event-scan KHÔNG CÓ HẠN CHÓT.** `HAN_CHOT` 04:45 (`scripts/state.py`) CHỈ áp cho BẢN TIN ở Bước 1–5; bản tin gửi xong là hạn chót đã qua cửa. event-scan được chạy tới hết khung ca sáng (09:00) và trần job 130 phút. Cấm SKIP event-scan với lý do giờ/hạn chót/"không kịp" — `state.py skip event-scan` TỪ CHỐI (exit 13) mọi ghi chú viện cớ giờ. Vấp thật 25/09/2026: bản tin gửi 04:19, phiên này claim event-scan 04:19:47 rồi 35 giây sau tự SKIP "het gio truoc han chot 04:45"; phiên 04:41 lặp lại đúng lý do đó; không có tin sự kiện/tập trận/think-tank cả ngày. Chữ "sát giờ" ở các bước dưới nghĩa là sát 09:00 hoặc sát trần job, KHÔNG phải 04:45.

Đây là pipeline THỨ HAI, khoá RIÊNG (`event-scan`, khác `web-scan` ở trên) và **commit RIÊNG** — không
gộp vào commit bản tin, vì `notify-morning.yml` chỉ bắt tiền tố commit của pipeline này (email 🎖️ Sự
kiện & Tập trận khác hẳn email 📰 bản tin). Chỉ nơi kích là gộp lại (1 session), cơ chế khoá/gửi vẫn
tách như cũ.

1. `git pull --rebase origin main` rồi `python3 scripts/state.py claim event-scan`.
   - exit 10 (sáng nay đã xong) / exit 11 (phiên khác đang chạy): ghi 1 dòng SKIP vào log, commit +
     push log, DỪNG bước này (phiên vẫn coi là hoàn tất — bản tin 5 chủ đề ở Bước 5 đã xong).
   - exit 0: giữ khoá, làm tiếp. Ghi `[<giờ UTC>Z] START event-scan (CI, gop vao sang som)` vào log.
1b. **Dò cuộc tập trận CÒN THIẾU** (thêm 07/08/2026): `python3 scripts/do_tap_tran_thieu.py`.
   Vì sao đứng TRƯỚC bước 2: `tap_tran.py` sinh từ khoá từ chính `DATA.exercises` nên chỉ tìm tin cho
   cuộc ĐÃ CÓ TÊN — cuộc chưa có thì không ai tìm, không ai tìm thì không bao giờ vào danh sách. Đo
   07/08: 10 cuộc trong DATA, đọc tay ra **14 cuộc thiếu, 04 đang chạy**. Script hỏi theo KHUÔN
   (`<nước A> <nước B> exercise <tháng>`) nên không cần biết trước tên.
   - Nhóm **★ CÓ TÊN RIÊNG** → xác minh nguồn rồi gộp vào `/tmp/new_items_event.json` ở bước 2 dưới
     dạng `newExercises`.
   - Nhóm **○ KHÔNG TÊN** → hoạt động chung ngắn ngày; đọc rồi quyết. Đây đúng là nhóm bảng chuỗi
     tập trận vốn mù, đừng bỏ qua cả nhóm.
   - Mất ~3–4 phút, **KHÔNG phải cổng chặn** (luôn trả mã 0). Sát giờ hoặc mạng trục trặc thì bỏ
     bước này, ghi một dòng log rồi đi tiếp — mất bước phụ còn hơn trễ bản tin.
   - Sổ `logs/tap-tran-da-soi.json` chống báo lại tin đã đọc, phải `git add logs/` cùng lô.
2. Quét sự kiện + tập trận bằng agent (tool Agent, model "sonnet"): nhúng nguyên output
   `python3 scripts/add_news.py --recent-titles 20`; tìm sự kiện ngoại giao có ký kết trong 48h +
   diễn biến tập trận + tin liên quan; gộp `/tmp/new_items_event.json` (chỉ khoá newDipEvents/
   dipEventUpdates/newExercises/exerciseUpdates + date) rồi
   `python3 scripts/add_news.py /tmp/new_items_event.json`. Beat: `python3 scripts/beat_push.py event-scan`
   NGAY TRƯỚC khi giao agent, hai nhịp không cách quá ~15 phút. ⛔ Dùng đúng `beat_push.py`,
   KHÔNG `state.py beat` trần — lý do xem BƯỚC 3 của web-scan phía trên (vá 20/09/2026).
3. BỐI CẢNH + KHÁI NIỆM: mỗi cuộc tập trận MỚI hoặc đang diễn ra CHƯA có `background` → agent Sonnet
   viết `background` (2–4 câu, `\n` ngăn đoạn) + `concepts` ([{term,def}]). Ghi `/tmp/briefing.json`
   rồi `python3 scripts/set_exercise_briefing.py /tmp/briefing.json`.
   ⚠️ Bước NẠP file Word "thông tin nền" (`import_background_docx.py`) CHỈ chạy được ở máy local
   (file nằm trên Desktop Huy) — CI bỏ qua phần đó, chỉ làm phần agent sinh `background` ngắn.
3b. BÀI THINK-TANK (mỗi phiên sáng sớm, KHÔNG chỉ Chủ nhật):
   - `python3 scripts/add_analyses.py --candidates` → ứng viên HAI LỚP: `[RSS]` 27 viện có feed +
     `[HTML]` 10 viện quét thẳng trang danh sách (thêm 30/07/2026). Dòng ⚠️ "Trang HTML KHÔNG ra
     link bài nào" nghĩa là viện đó đổi giao diện, KHÔNG phải hôm nay không có bài — ghi vào tóm
     tắt cuối phiên để phiên local sửa `THINKTANK_HTML`, đừng bỏ qua.
   - Giao agent Sonnet chọn 4–6 bài, phủ ít nhất 2–3 khu vực (1–2 bài trọng tâm cũ: Úc/AUKUS · Biển
     Đông · CNQS · Mỹ-Trung-Đài Loan; 1–2 bài vùng khác đang có chuyện). LOẠI: chính trị
     xã hội nội bộ Mỹ, quảng bá viện, điểm sách/điểm báo. Agent MỞ ĐỌC (WebFetch) rồi viết tiếng Việt
     đủ field. Số liệu mập mờ → BỎ, không đoán.
   - `title` phải DỊCH sang tiếng Việt. `region` BẮT BUỘC, chép đúng một nhãn trong 10 nhãn: `Châu Âu/NATO`
     · `Trung Đông` · `Đông Á` · `Toàn cầu` · `Châu Mỹ` · `Ấn Độ Dương - Thái Bình Dương` · `Châu Phi` ·
     `Nam Á` · `Bắc Cực` · `Trung Á`. Đông Nam Á và Biển Đông gán `Đông Á`; Úc gán `Ấn Độ Dương - Thái
     Bình Dương`; Ấn Độ, Pakistan, Afghanistan gán `Nam Á`; Caucasus gán `Trung Á`; Greenland gán `Bắc Cực`.
   - Ghi `/tmp/analyses.json` rồi `python3 scripts/add_analyses.py /tmp/analyses.json`. Bài hỏng bị từ
     chối riêng, các bài khác vẫn vào kho. Thấy dòng `⛔ TỪ CHỐI` thì sửa trong file
     `/tmp/analyses.json.tu-choi.json` rồi chạy lại đúng file đó MỘT lần; vẫn trượt thì bỏ bài, đi tiếp.
   - **SINH KHÁI NIỆM cho chính những bài vừa nạp** (29/07/2026): mỗi bài rút 1–3 thuật ngữ người
     đọc phổ thông không hiểu ngay, định nghĩa tiếng Việt 1–3 câu ĐỌC RIÊNG VẪN HIỂU. Ghi
     `/tmp/kn-analyses.json` = `[{"url":"...","concepts":[{"term":"...","def":"..."}]}]` rồi
     `python3 scripts/set_analysis_concepts.py /tmp/kn-analyses.json`. Bài không có thuật ngữ đáng
     lưu thì BỎ HẲN khỏi mảng (đừng khai mảng concepts rỗng — guardrail chặn). Guardrail còn chặn:
     url lạ · thiếu term/def · def dưới 40 ký tự · term quá 90 ký tự · trùng term trong cùng bài ·
     quá 6 khái niệm/bài. Trùng với khái niệm bài khác thì không sao, web tự khử trùng.
4. CHỦ NHẬT (`TZ='Asia/Ho_Chi_Minh' date +%u` = 7): báo cáo tuần.
   `python3 scripts/weekly_context.py --out /tmp/weekly_ctx.json` → giao 1 agent model "opus" (BẮT
   BUỘC Opus) đọc file, viết nhận định tuần 3 nước kèm link nội dòng markdown dùng đúng url ngữ liệu
   → ghi `/tmp/weekly.json` (us→cn→ru, không kèm generatedAt) → `python3 scripts/add_weekly.py /tmp/weekly.json`.
5. Kết thúc — LUÔN một trong ba: `state.py done event-scan "<tóm tắt>"` / `skip` / `fail` (vẫn push log).
   Commit tiền tố (QUYẾT ĐỊNH email sáng, KHÁC tiền tố `Cap nhat ban tin`):
   - Có sự kiện/tập trận: `Cap nhat su kien DD/MM: +N su kien/tap tran[, +M bai think-tank][, bao cao tuan]`
   - CHỈ báo cáo tuần: `Dang bao cao tuan DD/MM`
   - CHỈ think-tank: vẫn `Cap nhat su kien DD/MM: +M bai think-tank`
   - Rỗng thật: message tự do, không dùng 2 tiền tố trên.
   `git add index.html data/ logs/` (phải có `logs/state.json`; **`data/` là BẮT BUỘC** — bài
   think-tank nằm ở `data/analyses.json` từ 30/07/2026, bỏ sót thì bài nạp xong KHÔNG lên web
   mà cũng không có lỗi nào) → commit RIÊNG với commit bản tin → push
   (bị từ chối → `pull --rebase` rồi push lại).
6. Báo cáo cuối (gộp chung với báo cáo Bước 5): số sự kiện/tập trận, có báo cáo tuần không, trạng thái
   push của CẢ HAI commit.
