# NHẬT KÝ VÁ CỦA ĐIỂM TIN — phần lịch sử xẻ khỏi `CLAUDE.md` (bản thi hành)

Xẻ ra 18/12/2026 (việc 07 đợt đốt hạn mức) vì `CLAUDE.md` vượt trần `HeThong/khoe.py::TRAN_LUAT_MANG`.
File này **không tự nạp** và KHÔNG có script nào đọc; mở khi cần biết vì sao một luật hay một dòng nguồn ra đời.
Mỗi khối dưới đây dời NGUYÊN VĂN, chỗ cũ trong `CLAUDE.md` còn một dòng 📓 trỏ về đúng số khối.
Nhật ký các lượt xẻ trước (25/08 và 13/11/2026) nằm ở `docs/luat/*.md`, mục «Dời nguyên văn từ `CLAUDE.md`».

⚠ Thêm khối ở file này thì phải để lại dòng trỏ 📓 ở chỗ gốc trong `CLAUDE.md`. Cấm dời dòng BẢNG nguồn (`harvest.py` · `rss_check.py` · `probe_sources.py` đọc thẳng).

---

## Khối 01 · THANG XÁC MINH · bối cảnh dựng thang 27/07/2026

*Dời nguyên văn ngày 18/12/2026 từ `CLAUDE.md` dòng 123-126 (trước khi xẻ).*

Trước đây chỉ có luật cụt "không chắc link thì bỏ", nên thực tế xử lý lệch nhau: cùng ngày 27/07 tao
**bỏ** tin hợp đồng Space Force 400,4 triệu USD (vì search 6 trang chuyên ngành không ra) nhưng lại
**nạp** tin tàu 015-Trần Hưng Đạo (link gốc qdnd.vn trả 302 với mọi công cụ). Huy hỏi đúng chỗ: vấn đề
không phải "thiếu nguồn xác nhận" mà là **thiếu thang**. Thang chuẩn:

---

## Khối 02 · BẢNG ĐỘ GẦN NGUỒN · vì sao có bảng (06/08/2026)

*Dời nguyên văn ngày 18/12/2026 từ `CLAUDE.md` dòng 168-173 (trước khi xẻ).*

**VÌ SAO CÓ BẢNG NÀY.** Mục THANG XÁC MINH phía trên đã có sẵn dòng luật *"truyền thông nhà
nước độc tài: chỉ dùng cho phát ngôn của chính họ; sự kiện tranh chấp/thương vong phải có
nguồn thứ hai"* từ 27/07/2026. Luật đúng và đủ — thứ thiếu là **chỗ tra**: nó gọi tên LOẠI
nguồn chứ không gọi tên HÃNG, nên mỗi lượt quét lại phải xếp loại bằng phán đoán (*"Zona
Militar thuộc loại nào?"*, *"The Epoch Times thì sao?"*), phán đoán đó không được ghi lại ở
đâu, và không cổng nào đo được nó đã xảy ra hay chưa. Bảng biến phán đoán ấy thành phép tra.

---

## Khối 03 · BẢNG ĐỘ GẦN NGUỒN · số đo lúc dựng 06/08/2026

*Dời nguyên văn ngày 18/12/2026 từ `CLAUDE.md` dòng 218-222 (trước khi xẻ).*

**Số đo lúc dựng (06/08/2026):** bảng khớp 61% số tin đang sống (388/638) — tin thế giới 65%,
tin Mỹ 66%, tin bị loại 34%, mạng xã hội 54%; kho bài think-tank khớp 87% (443/506). Phần hụt
lớn nhất là mục Bị loại: 56/86 tin đến từ báo trong nước qua Báo Mới, chưa có tên nào trong
bảng. Độ gần 4 xuất hiện 07 lần trong dữ liệu sống (Global Times ×2, The Epoch Times ×1, cộng
04 tài khoản mạng xã hội) — tức cổng có việc thật để làm.

---

## Khối 04 · URL RSS · kết quả lượt verify 22/07/2026

*Dời nguyên văn ngày 18/12/2026 từ `CLAUDE.md` dòng 275-277 (trước khi xẻ).*

Trước đây bảng này chỉ tổng hợp qua WebSearch và tự ghi "CHƯA VERIFY" (môi trường cũ chặn `curl`).
Máy hiện tại mạng thông nên đã mở thử **từng URL**: kiểm HTTP code, parse XML, đếm `<item>`, đo bài
mới nhất cách bao lâu. Kết quả: **23 nguồn chạy tốt · 3 sửa được URL · 5 bỏ hẳn · 1 gần như chết**.

---

## Khối 05 · Nguồn mới 21/09/2026 · đối chiếu tên với `du-lieu/nguon.json` (05 tên chưa đồng bộ)

*Dời nguyên văn ngày 18/12/2026 từ `CLAUDE.md` dòng 486-490 (trước khi xẻ).*

Tên khớp `du-lieu/nguon.json`: SMH đã có sẵn (chỉ thêm URL feed, không phải hãng mới); Sky
News đã có sẵn cho `uk.xml` (chỉ thêm URL feed World). 04 tên hãng THẬT SỰ mới — Crikey, The
Conversation, Channel News Asia, The Straits Times, Financial Times (05 tên) — CHƯA đồng bộ
vào `data/do-gan-nguon.json` đợt này: file đó sinh tự động từ app Rèn Phân Tích
(`scripts/dong_bo_do_gan.py --sinh`), ngoài phạm vi sửa của việc này.

---

## Khối 06 · Trang chính thức Mỹ có RSS · bối cảnh đối chiếu file Huy gửi 27/07/2026

*Dời nguyên văn ngày 18/12/2026 từ `CLAUDE.md` dòng 493-496 (trước khi xẻ).*

Huy gửi file `trang chính thống của Mỹ.doc` (199 URL / 85 domain) và bảo kiểm xem đã có chưa. Kết quả
đối chiếu: **199/199 URL ĐÃ có** trong `docs/nguon-chinh-thuc-my.md` từ 22/07 — nhưng đó chỉ là **danh
sách tra cứu**, không nằm trong đường quét: **0/85 domain có trong bảng RSS**, và **76/85 chưa bao giờ
đóng góp một tin nào**. Đúng bệnh "có mục mà không có đường nạp thì mục chết".

---

## Khối 07 · Trang .mil · đảo lại 30/07/2026 (06 trang quân chủng sang bảng HTML, số đo CI)

*Dời nguyên văn ngày 18/12/2026 từ `CLAUDE.md` dòng 540-546 (trước khi xẻ).*

🔄 **ĐẢO LẠI 30/07/2026 — câu cũ *"trang HTML của chúng 403 với cả CI lẫn local (WAF chặn IP
datacenter)"* là kết luận của một CÔNG CỤ ĐO SAI, không phải của các trang đó.** Cả 06 tên miền đều
trả **200 và thân sạch** khi đi bằng vân tay TLS Chrome, nên cả 06 nay nằm trong bảng
**"🕸️ TRANG HTML QUÉT TRỰC TIẾP"** và `harvest.py` quét chúng qua lớp `[HTML]`. Số đo CI 30/07
(run 30516868251): PACOM **228.361B** · Navy 114.720B · JCS 74.037B · USCG 68.712B · Marines 65.170B ·
CENTCOM 46.728B. Ở local, Navy (114.451B) và Marines (65.170B) cũng lấy được; 04 cái còn lại vướng
**DNS**, không vướng WAF — chi tiết và cách phân nhãn `cả hai`/`CI` ghi ở chính bảng đó.

---

## Khối 08 · Thang 06 đường · đo thật lúc cắm 30/07/2026 và lỗi `id_` của `duong_wayback()`

*Dời nguyên văn ngày 18/12/2026 từ `CLAUDE.md` dòng 578-589 (trước khi xẻ).*

- **Đo thật lúc cắm** (đợt quét 108 nguồn RSS+HTML hôm đó, 6 nguồn hoàn toàn hỏng với "1 lượt
  curl_cffi"): thang cứu thêm **`spaceforce.mil`** (RSS, qua `wayback` — bản lưu còn trong khung nới
  CNQS 3 ngày) và **`navy.mil`** (HTML, qua `wayback` — 4 candidate mới, trước đó 0). Chạy lại đầy đủ
  cùng ngày còn cứu thêm `thediplomat.com` và `af.mil` (RSS, cả hai qua `wayback`). Vẫn KHÔNG cứu được
  `army.mil`/`marines.mil` hôm đó vì DNS zone `.mil` sập thật trong phiên đo (đúng bệnh "chập chờn") và
  bản lưu Wayback của chúng quá cũ (vài tháng, ngoài mọi khung ngày) — thang không phải phép màu, chỉ
  là thêm một lượt thử theo đúng cấu hình đã đo cho từng tên miền.
- **Nhân đợt đo này bắt được một lỗi thật trong CHÍNH `congcu/lay_trang.py`:** `duong_wayback()` thiếu
  modifier `id_` nên nội dung RSS/XML có lúc trả về đúng trang phát lại của Wayback (giao diện JS, 0
  mục) thay vì byte gốc đã lưu — đã vá tại nguồn (thêm `id_` vào URL), nghiệm thu chéo trên 8 domain
  khác đang dùng wayback trong `bang-tra-web.json`: không domain nào mất rescue, chỉ nhẹ hơn (không
  dính banner Wayback). Ca test `ca_26` trong `congcu/test-lay-trang.py` canh đúng chỗ này.

## Dời nguyên văn từ `CLAUDE.md` ngày 29/12/2026: Tin nước Anh rỗng câm (05/09/2026)

⛔ **TIN NƯỚC ANH TỪNG RỖNG CÂM VÌ HAI LỖI CHỒNG NHAU — vá 05/09/2026, đừng gỡ.** Huy hỏi
*"sao điểm tin sáng nay không có tin của Anh vậy?"*: bản tin sáng 05/09 mục chủ đề 2 có 02 tin,
không tin nào về Anh, trong khi cùng lúc đo được 06 ứng viên Anh ngày 04/09 hợp khung.
(i) `harvest.parse_date` cắt chuỗi theo độ dài cố định 24 ký tự theo mẫu `+0000`, nên múi giờ
Atom viết có dấu hai chấm (`+01:00`, dài 25) bị cụt và `%z` trượt — **20/20 item của feed Bộ
Quốc phòng Anh ra ngày `?`** rồi bị agent loại vì không rõ ngày, phiên nào cũng vậy. Vá bằng
`fromisoformat` đứng trước, `strptime` lùi xuống làm lưới hứng. (ii) Gán cứng chủ đề chỉ tra
theo TÊN feed nên 12/20 item gov.uk không tự nhắc "UK"/"British" trong tiêu đề thì rơi hẳn
(*"Key milestone reached for future Navy support ship"*, *"CDLS Industry Commendations 2026"*)
— vá bằng `FORCE_TOPIC_URL` tra theo URL cho 03 nguồn chuyên tin Anh (gov.uk MoD · UK Defence
Journal · Navy Lookout). ⚠️ **BBC News UK và Guardian Politics CỐ Ý đứng ngoài bảng gán cứng**
— hai feed đó trộn thể thao, tội phạm địa phương, giải trí; gán cứng là kéo rác vào chủ đề.
Bộ canh: `tests/test-ngay-feed-va-gan-chu-de.py` — **14 ca (07 ca PHẢI CHẶN) · `--tu-kiem` bắt
6/6 bản hỏng**, đã nạp `BO_TEST` của `HeThong/khoe.py`.

## Dời nguyên văn từ `CLAUDE.md` ngày 29/12/2026: Domain đã thử không dùng được 21/09/2026

⛔ **Domain đã thử KHÔNG dùng được ngày 21/09/2026 — đừng thử lại:**
- Úc: The New Daily (403) · Australian Defence Magazine (404) · Australian Institute of
  International Affairs (301) · Parliament of Australia `aph.gov.au` (302, cần đăng nhập) ·
  PM.gov.au `/rss/media-releases` (404) · Home Affairs (404) · Australian Federal Police
  (404) · DFAT `rss.xml` (sống nhưng là danh mục tĩnh "Heads of Government" theo từng nước,
  bài mới nhất 28/10/2025 — không phải feed tin) · 7NEWS `/rss` (sống, 100 item nhưng gần
  hết thể thao/tội phạm/giải trí, mật độ tin chính trường quá thấp để đáng thêm) · SBS News
  (timeout) · AAP (404) · Canberra Times mọi biến thể `/rss/*.xml` (404, trang đổi cấu trúc).
- Biển Đông: Malay Mail (sống nhưng thuần tin nội địa Malaysia) · Bangkok Post topstories
  (sống nhưng thuần tin nội địa Thái — Thái không phải bên tranh chấp) · Jakarta Post/
  Jakarta Globe (404) · New Straits Times (404) · BenarNews (400) · Nikkei Asia
  `asia.nikkei.com/rss/feed/nar` (200 nhưng 0 item, rỗng) · USNI News (403) · Naval News
  (503, chặn bằng trang kiểm tra Cloudflare) · East Asia Forum (403) · Stimson Center (sống
  nhưng đứng, bài mới nhất 13 ngày trước lúc đo) · Splash247 (sống nhưng thuần tin thương
  mại hàng hải, không phải tin an ninh/tranh chấp) · Breaking Defense, Defense News (sống,
  chất lượng cao nhưng thuộc hẳn chủ đề CNQS Mỹ, không lệch Úc/Biển Đông — chủ đề đó đã đủ
  nguồn, không thêm để tránh phình bảng).
- Anh: RUSI (301/404) · IISS (403) · Chatham House (403) · Royal Navy `royalnavy.mod.uk`
  (403) · UK Parliament Commons Library (sống nhưng thuần chính sách nội địa — thuế, visa,
  không đụng quốc phòng/đối ngoại) · The Telegraph (402, tường phí) · Reuters UK (401) ·
  Politico Europe (403) · Sky News Politics (sống nhưng thuần chính trường nội địa Anh,
  trùng vùng phủ với Guardian Politics đã có).

## Dời nguyên văn từ `CLAUDE.md` ngày 29/12/2026: Chẩn đoán trang .mil 30/07/2026

⛔ **Câu cũ "máy Mac không phân giải nổi DNS zone `.mil`" ĐÚNG VỚI `af.mil`, SAI VỚI `army.mil`.**
Đo lại 30/07: `socket.getaddrinfo('www.army.mil')` trả **118.69.17.187** (node Akamai đặt trong hạ tầng
FPT), TLS bắt tay xong xuôi, rồi server trả **403 Access Denied** — tức bị chặn **vân tay TLS**, không
phải DNS. Đi bằng `impersonate="chrome"` thì ra 200 và 45 item nội dung THẬT (đã đọc tận nơi: bài
"21st Theater Signal Brigade holds change of command ceremony", pubDate 29/07/2026).
- **`dig` NÓI DỐI ở đây, `getaddrinfo` mới là thứ ứng dụng dùng.** `dig www.army.mil` trả *"connection
  timed out; no servers could be reached"* (nó hỏi thẳng authority của zone `.mil`, vướng DNSSEC) trong
  khi resolver hệ thống trả IP bình thường. Chẩn đoán DNS bằng `dig` rồi kết luận "không phân giải được"
  là cách sinh ra ghi chú sai này. Kiểm bằng `python3 -c "import socket;print(socket.getaddrinfo(h,443))"`.
- **Đo đa luồng cho ra kết quả SAI ở đây.** Vòng dò 8 luồng chấm cả `af.mil` lẫn `army.mil` là `000`;
  đo lẻ tuần tự thì `af.mil` ra **200/20 item** còn `army.mil` ra **403**. Cùng bẫy đã ghi ở mục "Kết quả
  dò TOÀN BỘ nguồn": thấy nguồn đang dùng bỗng báo hỏng thì **kiểm lại lẻ** trước khi gạch tên.
- `af.mil` vẫn thuộc nhóm chập chờn (getaddrinfo lúc được lúc không) → cứ để trong bảng, `kiem_nguon.py`
  xếp nó vào nhóm VÀNG "chỉ CI lấy được ổn định", không kêu ĐỎ mỗi sáng.
