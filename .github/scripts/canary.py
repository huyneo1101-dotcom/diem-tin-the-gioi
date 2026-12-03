#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CANARY — báo khi bản tin KHÔNG tới nơi, tức là báo cái IM LẶNG.

    python3 .github/scripts/canary.py --ca toi      # sau lớp vét tối
    python3 .github/scripts/canary.py --ca sang     # sau lớp cuối sáng sớm
    python3 .github/scripts/canary.py --ca sukien   # sau lớp cuối event-scan
    DRY_RUN=1 python3 .github/scripts/canary.py --ca toi   # in ra màn hình, không gửi

VÌ SAO CẦN (chỉ thị Huy 27/07/2026): mọi cảnh báo hiện có đều do CHÍNH routine phát ra —
workflow đỏ, job fail, tin nhắn lỗi. Tất cả đòi routine phải CHẠY mới báo được. Nhưng kiểu
hỏng nguy hiểm nhất không phải "chạy rồi lỗi", mà là **không chạy phát nào**:
  · máy Mac đóng nắp, caffeinate không giữ nổi -> lớp local không nổ;
  · GitHub bỏ cron lúc tải cao (đã xảy ra sáng 27/07, chính vì thế mới dời 04:30 -> 04:00);
  · token/quota hết -> phiên quét chết trước khi push -> `notify-email.yml` kích theo PUSH
    nên KHÔNG có push là KHÔNG có gì hết.
Cả ba đều im lặng tuyệt đối: 22h không thấy bản tin, Huy không phân biệt được "hôm nay không
có tin đáng" với "cả hệ thống chết từ chiều". Canary là con chim trong mỏ than — nó chỉ kêu
khi không khí đã hỏng.

HAI NGUYÊN TẮC LÀM NÓ CÓ GIÁ TRỊ — đừng "dọn cho gọn" mất:
 1. **KIỂM ĐẦU RA, KHÔNG KIỂM QUY TRÌNH.** Không hỏi "job có chạy không" (job xanh mà gửi rỗng
    vẫn là hỏng), mà hỏi "bản tin có tới tay không". Bằng chứng là `logs/da-gui-email.json` —
    sổ này chỉ được ghi ở BƯỚC CUỐI sau khi đã gửi xong mọi kênh, nên nó là dấu vết của việc
    đã-gửi-thật, không phải lời tự khai của một job.
 2. **NGƯỜI BÁO PHẢI KHÁC NGƯỜI LÀM.** Canary chạy ở workflow riêng, cron riêng, không import
    và không đụng gì tới đường quét. Nếu nó chết cùng lúc với routine thì nó vô nghĩa.

CHẠY SAU LỚP VÉT, KHÔNG PHẢI SAU HẠN CHÓT. Hạn chót email tối là 22:00, nhưng lớp vét CI 22:00
gửi tới ~22:22 — đó là thiết kế bình thường, không phải sự cố. Canary đặt 22:45 để không kêu
oan trong lúc lớp vét đang làm đúng việc của nó. Đổi lại, cảnh báo tới trễ hơn hạn ~45 phút:
đây là đánh đổi CÓ CHỦ Ý (thà báo muộn mà đúng, còn hơn báo sớm mà nhiễu — cảnh báo kêu oan
vài lần là Huy thôi đọc, lúc đó canary chết thật).

BA CA CHẨN ĐOÁN — canary phải nói được HỎNG Ở KHÂU NÀO, không chỉ "có gì đó sai":
 · sổ CÓ dòng của ca hôm nay          -> im lặng, không nhắn gì (ngày bình thường)
 · sổ TRỐNG mà `state.json` báo DONE  -> phiên quét xong nhưng bản tin không đi: hỏng ở khâu
                                         GỬI (notify-email.yml), hoặc phiên quét 0 tin nên
                                         không có commit nào để kích nó
 · sổ TRỐNG và state KHÔNG done       -> hỏng ở khâu QUÉT: in luôn lastRunAt/lastStatus/note
                                         để biết chết ở đâu mà không phải mở Actions

GIỚI HẠN ĐÃ BIẾT, ghi ra để sau này khỏi tưởng là bug:
 · Gửi TAY (bấm nút, không kèm `tu_dong=1`) KHÔNG ghi sổ (cố ý — xem notify-email.yml). Nên hôm
   nào phải gửi bù bằng tay thì canary vẫn kêu. Đúng hơn là sai: nó nhắc rằng ca tự động đã hỏng.
   Phiên quét CI kích notify thì CÓ ghi sổ (nó truyền `-f tu_dong=1`) — trước 28/07/2026 điều
   kiện chỉ là `event_name == 'push'` nên mọi bản tin do CI ra đều lọt sổ và canary kêu oan.
 · Bước ghi sổ có `continue-on-error` + retry push 5 lần. Push hỏng cả 5 lần thì bản tin đã
   tới tay mà sổ không có dòng nào -> canary kêu oan. Ca này hiếm và đã có `::warning::` riêng.
 · Ca `sukien` KHÔNG kiểm sổ mà kiểm `state.json`, vì `notify-morning.yml` cố ý không gửi khi
   không có sự kiện/tập trận/think-tank mới — "im lặng" ở đó là hành vi ĐÚNG, không phải hỏng.
   Thứ đáng kiểm là phiên event-scan có chạy xong hay không.
"""
import argparse
import datetime
import json
import os
import pathlib
import sys
import zoneinfo

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
# Seam để bộ test bơm sổ giả (cùng mẫu với `SOIMUC_REPO`/`MUCCAM_REPO`): ca sàn-theo-ngày phải
# dựng được nhiều lần gửi trong một ngày, mà sổ thật thì không dựng được điều kiện ấy theo ý
# muốn. Trên CI không ai đặt biến này nên đường chạy thật không đổi.
SO = pathlib.Path(os.environ.get("CANARY_SO") or (ROOT / "logs" / "da-gui-email.json"))
STATE = ROOT / "logs" / "state.json"
VN = zoneinfo.ZoneInfo("Asia/Ho_Chi_Minh")
# Câu báo khi bản tin ĐÃ gửi mà còn chỗ cần xem — bộ test đọc từ đây (Huy chốt 14/11/2026).
DA_GUI_CAN_XEM = "đã gửi nhưng còn chỗ cần xem"

# Đi bằng curl chứ không urllib — máy Huy có thiết bị chèn cert nên urllib trượt
# CERTIFICATE_VERIFY_FAILED. Chi tiết trong scripts/tg_api.py.
sys.path.insert(0, str(ROOT / "scripts"))
from tg_api import call, kiem_cau_hinh  # noqa: E402

# Ca -> (nhãn người đọc, pipeline trong state.json, ô sang/toi của pipeline đó)
# ⛔ CA `toi` KHÔNG CÒN CRON từ 18/09/2026 — phiên quét buổi tối đã bỏ hẳn theo chỉ thị Huy
# (*"chỉ cần gửi tin 4h sáng thôi, không phải quét và gửi buổi tối nữa đâu"*). Mã GIỮ LẠI để
# `workflow_dispatch --ca toi` còn soi được sổ của những đêm trước 13/09, và để sổ đã gửi —
# vốn mang 42 dòng nhãn `toi` — vẫn đọc ra được. Canh buổi tối thì không: không còn ai quét
# thì canary sẽ kêu oan mỗi đêm, mà cảnh báo kêu oan vài lần là hết ai đọc.
CA = {
    "toi":    ("bản tin TỐI (đã bỏ 18/09/2026 — chỉ soi lịch sử)", "web-scan", "toi"),
    "sang":   ("bản tin SÁNG SỚM",  "web-scan",   "sang"),
    "sukien": ("Sự kiện & Tập trận", "event-scan", "sang"),
}


def hom_nay() -> str:
    return datetime.datetime.now(VN).strftime("%Y-%m-%d")


def ngay_cua_ca(ca: str, luc: datetime.datetime) -> str:
    """Ngày mà một lần chạy/lần gửi THUỘC VỀ — không phải ngày trên đồng hồ.

    VẤP THẬT 28/07/2026: canary ca `toi` đặt cron 22:45 VN nhưng GitHub chạy lúc **00:23**
    (trễ 1h38 — hồ sơ repo vốn đã ghi cron trễ 5–20', hôm đó ăn hết biên 1h15 từ 22:45 tới
    nửa đêm). Qua nửa đêm thì `hom_nay()` nhảy sang ngày mới, nên canary đi hỏi "bản tin tối
    NGÀY MAI đâu" — bản đó còn 21 tiếng nữa mới tới, tất nhiên chưa có. Nó nhắn báo động
    trong khi bản tin tối 27/07 đã gửi lúc 21:37 và nằm trong sổ đàng hoàng. Tin nhắn tự mâu
    thuẫn ngay trên mặt chữ: tiêu đề "CHƯA có" mà dòng dưới in `lastRun … DONE`.

    Quy ước: **ca `toi` fire 21:00–22:30, nên mốc trước 12:00 thuộc về NGÀY HÔM TRƯỚC.**
    Ca `sang` và `sukien` cùng theo phiên sáng sớm (fire 04:00–05:30; từ 28/07/2026 event-scan
    chạy gộp trong chính phiên đó nên hai ca soi cùng một dải giờ) — cách nửa đêm hơn 13 tiếng
    nên không cần quy đổi; trễ tới mức đó thì hệ thống đã hỏng theo kiểu khác rồi.

    Dời cron sớm hơn KHÔNG chữa được gốc: độ trễ cron GitHub là thứ không ép được, chỉ mua
    thêm biên. Phải sửa cách tính ngày.
    """
    if ca == "toi" and luc.hour < 12:
        return (luc - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    return luc.strftime("%Y-%m-%d")


# Canary ca sáng/sự kiện đặt lịch 06:15 và 07:00. Chạy TRƯỚC mốc này nghĩa là GitHub đã đẩy
# lượt của HÔM QUA trễ qua nửa đêm, không phải lượt của hôm nay chạy sớm.
GIO_SOM_NHAT_CA_SANG = 6


def ngay_dang_hoi(ca: str, bay_gio: datetime.datetime) -> str:
    """Canary lúc này đang hỏi bản tin của NGÀY nào.

    VẤP THẬT 03/12/2026: GitHub đẩy hai lượt canary (06:15 và 07:00 ngày 02/12) trễ gần 19
    tiếng, chạy lúc 01:12 và 03:26 ngày 03/12. Canary đi hỏi bản tin sáng 03/12, lúc đó còn
    hơn 3 tiếng mới tới giờ quét, nên nhắn Huy hai tin báo động oan; bản tin 02/12 đã gửi
    09:10, bản 03/12 tới 04:41. Cùng họ lỗi 28/07 của ca tối, nhưng `ngay_cua_ca` KHÔNG sửa
    được ở đây: hàm đó còn quy đổi ngày cho từng dòng sổ, mà bản tin sáng gửi 04:41 phải
    thuộc đúng ngày của nó. Nên lùi ngày chỉ áp cho ĐỒNG HỒ của canary.
    """
    if ca in ("sang", "sukien") and bay_gio.hour < GIO_SOM_NHAT_CA_SANG:
        return (bay_gio - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    return ngay_cua_ca(ca, bay_gio)


def ngay_ca_tu_iso(ca: str, luc: str) -> str:
    """`ngay_cua_ca` cho một mốc ISO đọc từ sổ. Hỏng/thiếu giờ thì lùi về so ngày thô."""
    try:
        return ngay_cua_ca(ca, datetime.datetime.fromisoformat(luc))
    except (TypeError, ValueError):
        return luc[:10]


def doc_json(p: pathlib.Path):
    """Đọc file JSON, hỏng/thiếu thì trả None — canary không được chết vì file rác."""
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (ValueError, OSError) as e:
        print(f"[canary] {p.name} hỏng ({e}) — coi như không có", file=sys.stderr)
        return None


def lan_gui_trong_so() -> list:
    """Danh sách lần gửi trong sổ, đã kiểm dạng. Rỗng = sổ thiếu, hỏng, hoặc sai dạng.

    MỘT đường đọc sổ cho cả `da_gui` lẫn `cac_lan_gui_ngay`. Hai nơi tự mở sổ riêng thì phép
    kiểm dạng nằm hai bản, và bản hỏng của bộ test («bỏ phép kiểm dạng sổ») khớp hai chỗ nên
    không áp được — tự kiểm mất một phép thử mà không ai thấy. Đo thật 18/09/2026.
    """
    so = doc_json(SO)
    if not so or not isinstance(so.get("lan_gui"), list):
        return []
    return so["lan_gui"]


def da_gui(buoi: str, ngay: str) -> dict | None:
    """Lần gửi của ca `buoi` trong ngày `ngay`, hoặc None nếu chưa có.

    So bằng NGÀY CỦA CA (`ngay_ca_tu_iso`) chứ không phải ngày trên đồng hồ của `luc` — nhờ
    vậy một bản tin tối trôi qua nửa đêm (gửi 00:30 ngày 28) vẫn được tính cho ca tối ngày
    27, đúng như canary đang hỏi. Hai bên dùng CHUNG một hàm quy đổi; đừng để mỗi bên tự
    tính, lệch nhau là canary kêu oan mà không ai hiểu vì sao.
    """
    for lan in lan_gui_trong_so():
        if lan.get("buoi") == buoi and ngay_ca_tu_iso(buoi, str(lan.get("luc", ""))) == ngay:
            return lan
    return None


def cac_lan_gui_ngay(ngay: str) -> list:
    """Mọi lần gửi BẢN TIN thuộc NGÀY `ngay`, theo thứ tự trong sổ. Rỗng = ngày đó chưa gửi gì.

    ⛔ SÀN LÀ SÀN THEO NGÀY, KHÔNG PHẢI THEO TỪNG LẦN GỬI — chỉ thị Huy 18/09/2026, nguyên
    văn: *"sàn 5 là sàn theo ngày nhé"*. Trước đó `canh_bao_muc_cam` đếm `lan["urls"]` của
    đúng một lần gửi, nên một ngày phải gửi hai lần (bản chính hụt rồi gửi bù, hoặc lớp vét
    chạy lại) thì mỗi lần đều bị đo riêng và cả hai đều dưới sàn — cổng kêu hai lần cho một
    ngày vốn đã đủ tin khi cộng lại.

    Gộp CẢ ca `toi` lẫn ca `sang`: phiên tối đã bỏ nên ngày thường chỉ còn một ca, nhưng sổ
    lịch sử vẫn mang cả hai nhãn và một lần gửi bù buổi tối vẫn phải được cộng vào ngày của nó.
    Ca `sukien` KHÔNG tính — email 🎖️ sự kiện là kênh khác, không mang tin của 05 chủ đề, cộng
    vào là đếm thừa đúng những mục mà sàn đang canh.

    Ngày của mỗi lần gửi quy đổi bằng `ngay_ca_tu_iso` của CHÍNH ca ấy: bản tin tối trôi qua
    nửa đêm vẫn thuộc ca tối hôm trước. Đừng cắt `luc[:10]` cho gọn — lệch đúng nhóm tin mà
    quy ước này sinh ra để cứu.
    """
    return [lan for lan in lan_gui_trong_so()
            if str(lan.get("buoi") or "") in ("toi", "sang")
            and ngay_ca_tu_iso(str(lan.get("buoi")), str(lan.get("luc", ""))) == ngay]


def urls_ngay(ngay: str) -> list:
    """URL của MỌI bản tin đã gửi trong NGÀY `ngay` — khử trùng, giữ thứ tự gửi.

    ⛔ PHÉP GỘP NẰM Ở ĐÂY, KHÔNG NẰM Ở `soi_muc_cam` — và đó là chỗ đã vấp lúc dựng
    18/09/2026. `soi_muc_cam.urls_ngay` nạp `canary.py` thành MỘT MODULE RIÊNG
    (`_nap("canary_soi", …)`), nên `SO` mà module ấy đọc là sổ THẬT của repo, không phải sổ
    giả mà bộ test vừa gán vào `M.SO` của module đang chạy. Đo thật: 03 ca của
    `tests/test-canary-ban-tin.py` đang xanh chuyển sang đỏ vì canary đếm 43 URL của ngày
    29/07 thật thay vì 12 URL trong sổ giả. Lớp sàn vì vậy gọi thẳng hàm này; bản ở
    `soi_muc_cam` chỉ là lối vào cho CLI và trỏ ngược về đây.

    Khử trùng vì hai lần gửi trong ngày chồng nhau gần hết: đếm cả bản trùng thì một mục hụt
    tự "đủ sàn" chỉ nhờ được gửi hai lượt.
    """
    ra, da_thay = [], set()
    for lan in cac_lan_gui_ngay(ngay):
        for u in (lan.get("urls") or []):
            if u not in da_thay:
                da_thay.add(u)
                ra.append(u)
    return ra


def trang_thai_quet(pipeline: str, o: str, ngay: str) -> tuple[bool, str]:
    """(phiên quét đã DONE cho ô này hôm nay chưa, mô tả để đưa vào tin nhắn)."""
    st = doc_json(STATE)
    if not st or pipeline not in st:
        return False, "không đọc được logs/state.json"
    p = st[pipeline]
    xong = (p.get("lastSuccess") or {}).get(o) == ngay
    # Chi tiết máy (mã trạng thái, ghi chú thô) chỉ vào LOG; tin nhắn đi bằng lời thường.
    print(f"[canary] {pipeline}: lastRun {p.get('lastRunAt', '?')} · {p.get('lastStatus', '?')}"
          f" · {(p.get('note') or '')[:300]}")
    return xong, mo_ta_lan_chay(p.get("lastRunAt"), p.get("lastStatus"))


# Tin cảnh báo đọc trên điện thoại, người nhận không rành kỹ thuật (Huy chê 03/12/2026).
TRANG_THAI_DE_HIEU = {"DONE": "đã chạy xong", "SKIP": "máy tự bỏ qua, không quét",
                      "RUNNING": "chạy dở rồi dừng giữa chừng", "FAIL": "bị lỗi giữa chừng"}
# Cấm xuất hiện trong mọi tin canary gửi đi — bộ test đọc thẳng danh sách này.
TU_KY_THUAT_CAM = ("lastRun", "lastSuccess", "SKIP", "RUNNING", "DONE", "CI ", "local ",
                   "gh workflow", "KHUNG_GIO", "pipeline", "Pipeline", "cron", ".yml", "state.json")


def mo_ta_lan_chay(luc, status) -> str:
    trang_thai = TRANG_THAI_DE_HIEU.get(str(status or ""), "chưa rõ kết quả")
    try:
        t = datetime.datetime.fromisoformat(str(luc)).astimezone(VN)
        return f"Lần chạy gần nhất: {t:%H:%M} ngày {t:%d/%m}, {trang_thai}."
    except (TypeError, ValueError):
        return "Không đọc được lần chạy gần nhất."


def gui(text: str) -> int:
    """Gửi cảnh báo — CHỈ tới chat của Huy. 0 = xong, 1 = gửi hỏng.

    ⚠️ TRƯỚC 28/07/2026 GỬI TỚI MỌI CHAT TRONG DANH SÁCH TRẮNG — sai đối tượng. Nội dung
    cảnh báo là *"hỏng ở khâu QUÉT · lastRun … · Chạy tay: gh workflow run claude-web-scan.yml"*:
    người đọc bản tin không làm gì được với nó, không kiểm chứng được, và cũng không xoá đi
    được. Với họ đó thuần tuý là rác — mà rác gửi cho người khác thì chính Huy cũng không dọn
    hộ được, vì bot chỉ xoá được tin trong 48h và Huy không có mặt trong đoạn chat đó.
    Cảnh báo hạ tầng là việc của người vận hành. Bản tin hụt thì người đọc tự thấy bằng việc
    không có bản tin — không cần thông báo kỹ thuật.
    """
    if os.environ.get("DRY_RUN") == "1":
        print("--- DRY_RUN, không gửi ---")
        print(text)
        return 0
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chats = [c.strip() for c in os.environ.get("TELEGRAM_CHAT_ID", "").split(",") if c.strip()]
    # Thiếu secret ở ĐÂY là ca tệ nhất trong cả repo: canary chỉ chạy tới dòng này khi bản tin
    # ĐÃ hụt, nên "thoát êm" nghĩa là nuốt luôn tiếng kêu cuối cùng — hỏng chồng hỏng, tuyệt
    # đối im lặng. Vì thế nó đi chung một cổng với send_telegram: mất secret là ĐỎ.
    rc = kiem_cau_hinh(token, chats, "canary")
    if rc is not None:
        # Kênh tắt có chủ ý (rc=0) thì vẫn phải để lại dấu vết: bản tin đang hụt thật.
        if rc == 0:
            print(f"::warning::canary có cảnh báo nhưng kênh Telegram đang tắt:\n{text}")
        return rc
    # Chỉ chat CHỦ. Quy ước giống telegram_bot.py: phần tử ĐẦU trong TELEGRAM_CHAT_ID, ghi đè
    # bằng TELEGRAM_OWNER_CHAT. Kiểm cấu hình vẫn soi cả danh sách (ở trên) để mất secret là đỏ.
    chu = os.environ.get("TELEGRAM_OWNER_CHAT", "").strip() or chats[0]
    loi = 0
    for chat in [chu]:
        r = call(token, "sendMessage",
                 {"chat_id": chat, "text": text, "disable_web_page_preview": True})
        if r.get("ok"):
            print(f"[canary] đã báo tới chat …{chat[-4:]}")
        else:
            # In mô tả lỗi nhưng KHÔNG in token/chat đầy đủ — log Actions của repo public.
            print(f"[canary] gửi tới …{chat[-4:]} HỎNG: {r.get('description')}", file=sys.stderr)
            loi = 1
    return loi


# ---------------------------------------------------------------------------
# LỚP ĐO THỨ HAI (21/08/2026): BẢN NGƯỜI DÙNG ĐANG THẤY
# ---------------------------------------------------------------------------
# Vì sao phải có: mọi phép đo phía trên đều đọc FILE TRONG REPO (sổ đã gửi, state.json). Cả ba
# đều báo ĐẠT trong khi trang web đứng im ở bản cũ — đúng ca đã xảy ra sáng 21/08/2026: bản tin
# 04:17 nạp đủ, email đi đủ, sổ ghi đủ, canary im lặng, mà https://…github.io vẫn là bản 01:24.
# Nguyên nhân: commit do Actions đẩy bằng GITHUB_TOKEN không kích hoạt `on: push` của pages.yml
# (đã vá ở pages.yml bằng nhánh `workflow_run`) — nhưng lớp đo này phải giữ, vì nó canh HỆ QUẢ
# (trang có đúng bản không) chứ không canh NGUYÊN NHÂN (một cách dựng lại trang cụ thể).
# Phép so là sha1 kiểu git blob: khớp bit-đối-bit hay không, không suy diễn từ nội dung.
# Seam CHỈ để bộ test trỏ vào máy chủ giả trên 127.0.0.1 (xem tests/test-canary-web-lech.py).
# ⛔ KHÔNG khai biến này trong workflow — khai là lớp đo đi hỏi một trang khác rồi báo đạt.
# Ca [09] của bộ test canh đúng chiều đó: canary.yml không được chứa `CANARY_WEB_URL`.
WEB_URL = os.environ.get("CANARY_WEB_URL") or "https://huyneo1101-dotcom.github.io/diem-tin-the-gioi/index.html"


def bam_blob(data: bytes) -> str:
    """sha1 kiểu git blob — so được thẳng với `git hash-object index.html`."""
    import hashlib
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def kiem_web(url: str = WEB_URL) -> tuple[bool, str]:
    """(khớp, mô tả). Đi bằng curl chứ không urllib — cùng lý do với tg_api.

    Không đo được (mạng hỏng, HTTP != 200) thì trả (True, …): canary chỉ kêu khi ĐO ĐƯỢC và
    THẤY LỆCH. Kêu vì không đo được là kêu oan, mà kêu oan vài lần là Huy thôi đọc.
    """
    import subprocess
    if os.environ.get("CANARY_BO_KIEM_WEB") == "1":
        return True, "đã tắt lớp đo web bằng CANARY_BO_KIEM_WEB (chỉ dùng trong test offline)"
    trong_repo = ROOT / "index.html"
    if not trong_repo.exists():
        return True, "không có index.html trong repo — bỏ qua"
    try:
        r = subprocess.run(
            ["curl", "-sS", "-L", "--max-time", "45", "-w", "\n%{http_code}", url],
            capture_output=True, timeout=60)
    except Exception as e:  # noqa: BLE001
        return True, f"không tải được trang (bỏ qua): {e}"
    if r.returncode != 0:
        return True, f"curl mã {r.returncode} (bỏ qua)"
    than = r.stdout
    cat = than.rfind(b"\n")
    ma = than[cat + 1:].decode().strip()
    than = than[:cat]
    if ma != "200":
        return True, f"HTTP {ma} (bỏ qua)"
    tren_web = bam_blob(than)
    mong_doi, cach = ban_mong_doi(trong_repo)
    tren_main = bam_blob(mong_doi)
    if tren_web == tren_main:
        return True, f"trang khớp bản trên main ({tren_main[:8]}, {cach})"
    return False, (f"trang đang phục vụ bản {tren_web[:8]} ({len(than):,} byte), "
                   f"còn main dựng ra {tren_main[:8]} ({len(mong_doi):,} byte, {cach})")


def ban_mong_doi(trong_repo) -> tuple[bytes, str]:
    """Bytes mà Pages ĐÁNG LẼ đang phục vụ, dựng lại từ index.html trên main.

    Từ 21/08/2026 `pages.yml` chạy `scripts/cat_nhe_trang.py --tai-cho` trước khi đóng gói
    artifact, nên bản trên web KHÔNG còn giống byte-đối-byte với file trong repo. So thẳng như
    trước là kêu lệch ở MỌI ca — kêu oan vài lần là Huy thôi đọc, tức lớp đo tự vô hiệu hoá.
    Phép cắt thuần tuý và tất định (cùng đầu vào ra cùng đầu ra) nên dựng lại rồi so vẫn là so
    bit-đối-bit, không suy diễn từ nội dung.
    Dựng lại hỏng vì bất cứ lý do gì thì lùi về so bản thô: thà đo thô còn hơn tắt lớp đo.
    """
    raw = trong_repo.read_bytes()
    try:
        sys.path.insert(0, str(ROOT / "scripts"))
        from cat_nhe_trang import cat_nhe  # noqa: PLC0415
        return cat_nhe(raw.decode("utf-8"))[0].encode("utf-8"), "bản dựng nhẹ"
    except Exception:  # noqa: BLE001
        return raw, "bản thô (không dựng lại được)"


# ---------------------------------------------------------------------------
# LỚP ĐO THỨ BA (05/09/2026): MỤC CÂM — "mục này đáng lẽ có tin, sao rỗng?"
# ---------------------------------------------------------------------------
# Vì sao phải có: hai lớp trên hỏi bản tin CÓ TỚI NƠI KHÔNG, không lớp nào hỏi TRONG BẢN TIN
# CÓ GÌ. Sáng 05/09/2026 Huy hỏi "sao điểm tin sáng nay không có tin của Anh vậy?" — hai lỗi
# câm trong harvest.py (ngày Atom `+01:00` bị cắt cụt · gán cứng chủ đề chỉ tra theo tên feed)
# đã sống từ 01/09, qua ít nhất 08 phiên quét, mà canary im, rss_check im, khoe.py im: cả ba
# đều báo đạt vì cả ba đều đúng phạm vi của mình. Người phát hiện là Huy, không phải máy.
# Phép đo và toàn bộ lý lẽ nằm ở `scripts/soi_muc_cam.py` — ở đây CHỈ gọi, không chép logic.
# Hỏng trong lớp này KHÔNG được làm canary chết: nó là lớp thêm, còn hai lớp kia là lý do
# canary tồn tại. Tắt bằng CANARY_BO_SOI_MUC=1 (dùng cho test offline).


def _soi_muc():
    sys.path.insert(0, str(ROOT / "scripts"))
    import soi_muc_cam  # noqa: PLC0415
    return soi_muc_cam


def canh_bao_muc_cam(ca: str, o: str, lan: dict | None, ngay: str) -> list:
    """Dòng cảnh báo của lớp MỤC CÂM. Rỗng = không có gì để kêu.

    Lớp SÀN chỉ chạy khi sổ ĐÃ có dòng gửi: bản tin chưa đi thì canary đã kêu ở lớp một rồi,
    kêu thêm "mọi mục 0 tin" là hai tin nhắn cho cùng một sự cố.

    ⛔ `ngay` BẮT BUỘC, không có mặc định — sàn đếm theo NGÀY (chỉ thị Huy 18/09/2026), tức
    cộng URL của mọi lần gửi trong ngày rồi mới so sàn. Cho `ngay` một giá trị mặc định thì
    chỗ gọi nào quên truyền sẽ lặng lẽ quay về đếm theo từng lần gửi — cổng vẫn xanh mà đo
    sai, tức fail về phía IM.
    Lớp NGUỒN gọi mạng ~40 giây nên chỉ chạy ca `sang`, một lượt mỗi ngày — feed hỏng cách
    hôm nay vài giờ hay vài chục giờ thì cũng cùng một việc phải làm, không đáng ba lượt.
    """
    if os.environ.get("CANARY_BO_SOI_MUC") == "1":
        return []
    ra = []
    try:
        S = _soi_muc()
    except Exception as e:                                             # noqa: BLE001
        print(f"[canary] không nạp được soi_muc_cam ({e}) — bỏ lớp mục câm", file=sys.stderr)
        return []
    if lan is not None:
        try:
            # Gộp cả ngày. Sổ không cho gộp được gì thì lùi về URL của chính lần gửi này —
            # đo hẹp còn hơn tắt lớp đo.
            urls = urls_ngay(ngay) or (lan.get("urls") or [])
            dem = S.dem_muc(urls)
            print(f"[canary] sàn mục (gộp {len(urls)} URL của cả ngày {ngay}): "
                  + " · ".join(f"{t.split('› ')[-1]}={n}" for t, n in dem))
            ra += S.keu_san(dem)
        except Exception as e:                                         # noqa: BLE001
            print(f"[canary] lớp sàn hỏng ({e}) — bỏ qua", file=sys.stderr)
    try:
        ra += S.khai_gan_cung_tuot()
    except Exception as e:                                             # noqa: BLE001
        print(f"[canary] lớp gán cứng hỏng ({e}) — bỏ qua", file=sys.stderr)
    # CANARY_BO_SOI_FEED=1 tắt RIÊNG lớp nguồn — lớp DUY NHẤT gọi mạng (88 feed, ~40 giây).
    # Khác `CANARY_BO_SOI_MUC` vốn tắt sạch cả ba lớp. Dựng 18/09/2026 để ca "phải IM" của
    # `tests/test-canary-ban-tin.py` chạy được offline: ca ấy canh nhánh SAI GIỜ có kêu oan
    # không, mà nó lại đi tải 88 nguồn thật rồi đỏ vì "NGUỒN CÂM CHỦ ĐỀ" của hôm chạy test —
    # một ca đỏ vì lý do chẳng liên quan gì tới thứ nó khẳng định. Tắt cả lớp mục câm thì ca
    # mất luôn phần canh lớp SÀN, nên seam phải hẹp đúng một lớp.
    if ca == "sang" and os.environ.get("CANARY_BO_SOI_FEED") != "1":
        try:
            kq = S.soi_feed()
            print(f"[canary] soi {len(kq)} feed "
                  f"(tải được {sum(1 for r in kq if not r['loi'] and r['n'])})")
            ra += S.keu_feed(kq)
        except Exception as e:                                         # noqa: BLE001
            print(f"[canary] lớp nguồn hỏng ({e}) — bỏ qua", file=sys.stderr)
    return ra


def ngoai_khung_gio(o: str, luc: str) -> str:
    """Lần gửi này có nằm ngoài khung giờ của ca không. Chuỗi rỗng = đúng giờ.

    Không đọc được (thiếu mốc, state.py đổi) thì trả rỗng: canary kêu oan vài lần là hết ai
    đọc, mà lớp `tests/test-do-gio-ban-tin.py` trong bảng khám đã canh đúng chỗ này.
    """
    try:
        import importlib.util
        sp = importlib.util.spec_from_file_location("st", ROOT / "scripts" / "state.py")
        m = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(m)
        dau = m.KHUNG_GIO[o][0]
        cuoi = m.HAN_CHOT[o]   # cạnh trên là HẠN CHÓT tới tay, không phải cạnh khung khởi động
        t = datetime.datetime.fromisoformat(luc).astimezone(VN)
    except Exception:                                             # noqa: BLE001
        return ""
    phut = t.hour * 60 + t.minute
    if dau <= phut <= cuoi:
        return ""
    return (f"gửi lúc {t:%H:%M}, ngoài khung {dau // 60:02d}:{dau % 60:02d}-"
            f"{cuoi // 60:02d}:{cuoi % 60:02d} giờ VN của ca `{o}` "
            f"(hạn chót {cuoi // 60:02d}:{cuoi % 60:02d})")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ca", required=True, choices=list(CA))
    args = ap.parse_args()

    nhan, pipeline, o = CA[args.ca]
    bay_gio = datetime.datetime.now(VN)
    # Lớp đo web chạy ở MỌI ca và độc lập với kết quả ca đó: bản tin tới tay qua email vẫn có
    # thể vắng mặt trên web, và ngược lại. Mã thoát gộp ở cuối.
    loi_web = 0
    khop_web, mota_web = kiem_web()
    print(f"[canary] web: {mota_web}")
    if not khop_web:
        print(f"::warning::canary web: {mota_web}")
        loi_web = gui(f"⚠️ {bay_gio.strftime('%H:%M')}, trang web Điểm Tin vẫn hiện bản cũ.\n\n"
                      f"Bản tin có thể đã gửi đủ qua email, nhưng ai mở trang web vẫn thấy bản "
                      f"trước.\n\nCần sửa thì bảo Claude: “dựng lại trang Điểm Tin”.")
    # NGÀY CỦA CA, không phải ngày đồng hồ — xem `ngay_cua_ca`. Tin nhắn cũng hiện ngày này
    # chứ không hiện ngày hôm nay: canary chạy 00:23 mà báo "28/07 chưa có bản tin tối" thì
    # đọc vào tưởng đang nói về tối nay, trong khi nó đang nói về tối HÔM QUA.
    ngay = ngay_dang_hoi(args.ca, bay_gio)
    ngay_vn = datetime.datetime.strptime(ngay, "%Y-%m-%d").strftime("%d/%m")
    gio_vn = bay_gio.strftime("%H:%M")

    # --- Ca sukien: kiểm PHIÊN QUÉT, không kiểm sổ gửi (xem docstring) ---
    if args.ca == "sukien":
        xong, mota = trang_thai_quet(pipeline, o, ngay)
        if xong:
            print(f"[canary] {nhan} {ngay}: phiên event-scan DONE — im lặng.")
            return loi_web
        text = (f"⚠️ {gio_vn}, mục SỰ KIỆN & TẬP TRẬN ngày {ngay_vn} chưa được cập nhật.\n\n"
                f"Phần quét sự kiện chạy chung với bản tin sáng nhưng chưa chạy xong. {mota}\n\n"
                f"Máy đã thử hết các lượt trong buổi sáng, không tự chạy lại nữa. Cần cập nhật "
                f"thì bảo Claude: “quét Điểm Tin”.")
        print(f"::warning::canary {args.ca}: {mota}")
        return gui(text) + loi_web

    # --- Ca sang/toi: bằng chứng là SỔ ĐÃ GỬI ---
    lan = da_gui(o, ngay)
    if lan:
        # ⛔ CÓ GỬI CHƯA ĐỦ — PHẢI HỎI GỬI LÚC MẤY GIỜ (vá 31/08/2026).
        # Sáng 31/08 bản tin gửi lúc 01:25 (cron GitHub trễ 4h nên mốc TỐI tự nhận nhầm
        # thành ca sáng); canary chạy 06:15 thấy sổ CÓ dòng [sang] ngày 31/08 nên im lặng
        # tuyệt đối. Huy là người phát hiện, không phải máy. Khung giờ lấy từ
        # `scripts/state.py::KHUNG_GIO` — một bản gốc, không chép số sang đây.
        # ⛔ SAI GIỜ và MỤC CÂM là HAI lớp ĐỘC LẬP — trước 17/09/2026 nhánh SAI GIỜ `return`
        # ngay nên `canh_bao_muc_cam` không bao giờ chạy tới khi gửi trễ giờ. Sự cố thật
        # 17/09: bản tin sáng gửi 04:37 (trễ hạn 04:30) nên canary chỉ kêu SAI GIỜ, mục "Đối
        # ngoại Mỹ" 0 tin (mục câm thật) không được soi tới, không ai biết cho tới khi Huy tự
        # đọc bản tin và hỏi. Nay LUÔN chạy cả hai lớp rồi gộp vào một tin để không kêu hai
        # lần cho cùng một lần gửi.
        # ⛔ SAI GIỜ CHỈ GHI LOG, KHÔNG NHẮN TELEGRAM (Huy bỏ 23/09/2026): bản tin đã tới tay,
        # trễ vài phút không cần ai làm gì nên tin nhắn đó là rác. Vẫn ghi `::warning::` lên
        # GitHub để còn tra, và vẫn phải chạy tiếp lớp MỤC CÂM (bài học 17/09 ở trên).
        sai_gio = ngoai_khung_gio(o, lan.get("luc"))
        if sai_gio:
            print(f"::warning::canary {args.ca}: {sai_gio} (chỉ ghi log, không nhắn)")
        print(f"[canary] {nhan} {ngay}: đã gửi lúc {lan.get('luc')} "
              f"({len(lan.get('urls') or [])} tin).")
        # Bản tin tới nơi CHƯA CÓ NGHĨA LÀ ĐỦ — soi tiếp từng mục (xem `canh_bao_muc_cam`).
        canh = canh_bao_muc_cam(args.ca, o, lan, ngay)
        for c in canh:
            print(f"::warning::canary mục câm: {c.splitlines()[0]}")
        if not canh:
            print("[canary] mọi mục đủ sàn — im lặng"
                  + (" (sai giờ chỉ ghi log)." if sai_gio else "."))
            return loi_web
        # ⛔ Huy chốt 14/11/2026: bỏ chữ «MỤC HỤT» và bỏ đoạn đuôi «Sàn Huy chốt… · Soi:
        # python3 …» — lời nhắn chỉ nói chỗ nào cần xem, không kể luật hay lệnh sửa.
        return gui(f"⚠️ {gio_vn}, {nhan} ngày {ngay_vn} {DA_GUI_CAN_XEM}.\n\n"
                   + "\n\n".join(canh)) + loi_web

    xong, mota = trang_thai_quet(pipeline, o, ngay)
    if xong:
        khau = "Tin đã quét xong nhưng khâu gửi đi bị kẹt."
        viec = "Cần bản tin thì bảo Claude: “gửi lại Điểm Tin sáng nay”."
    else:
        khau = "Phiên quét chưa chạy xong nên chưa có gì để gửi."
        viec = "Cần bản tin thì bảo Claude: “quét Điểm Tin”."

    # Trình tự lớp thật nằm ở docs/LICH.md — chép số ra đây là thứ đã mục một lần rồi
    # (xem đầu docs/LICH.md). Ca `toi` không còn mốc nào: phiên tối bỏ hẳn 18/09/2026.
    text = (f"⚠️ {gio_vn}, {nhan} ngày {ngay_vn} chưa tới.\n\n"
            f"{khau} {mota}\n\n"
            f"Máy đã thử hết các lượt trong buổi sáng, không tự chạy lại nữa. {viec}")
    print(f"::warning::canary {args.ca}: {khau} | {mota}")
    return gui(text) + loi_web


if __name__ == "__main__":
    sys.exit(main())
