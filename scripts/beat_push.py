#!/usr/bin/env python3
"""NHỊP TIM `logs/state.json` RỒI PUSH NGAY — gộp cứng thành MỘT lệnh, không rời ra được.

VÌ SAO CÓ FILE NÀY (sự cố thật 19/09/2026, xem `logs/scan-2026-09-19.log` dòng [21:45Z]):
CI tự nhịp tim (`state.py beat web-scan`) hai lần cục bộ (04:31, 04:41 giờ VN) nhưng
KHÔNG đẩy lên git — commit đẩy gần nhất chỉ dừng ở checkpoint baseline (04:04). Máy Mac
chạy mốc vét 04:36 chỉ đọc được nhịp tim 04:04 qua git, tính ra 32 phút > `LOCK_STALE_MIN`
(30'), kết luận CI đã chết rồi GIÀNH KHOÁ trong khi CI vẫn sống (đang chờ 5 agent song
song trả kết quả). Hai phiên quét chồng, phí ~12 triệu token quy đổi vét lại đúng việc CI
đang làm dở; may CI push xong trước (04:45) nên không mất tin, nhưng đúng kiểu lỗi "may
mắn mới không mất" mà mục 17 CLAUDE.md coi là chưa vá.

NGUYÊN NHÂN GỐC: `state.py beat` chỉ ghi *state cục bộ* trong container CI — PUSH lên
remote là bước RIÊNG mà prompt CI tự gọi bằng lệnh `git` trần ở một chỗ khác trong bài.
Hai việc tách rời cho phép gọi vế đầu (ghi nhịp tim) mà quên vế sau (đẩy lên, chỗ MÁY
KHÁC thật sự nhìn thấy). Bản vá này gộp cứng hai việc thành một lệnh — "beat mà quên
push" không còn là lỗi có thể mắc, đúng nguyên tắc mục 5 CLAUDE.md: chặn bằng CƠ CHẾ,
không chặn bằng nhắc cẩn thận hơn.

CƠ CHẾ MERGE — dùng CHUNG lối "đọc-sửa-ghi trên đỉnh remote, không rebase" với
`logs/da-gui-email.json` (`.github/scripts/ghi_so_push.py`) và log ngày
(`scripts/ghi_log_push.py`): `state.json` cũng là file NHIỀU PHIÊN cùng ghi (web-scan +
event-scan chạy trong cùng session CI, cộng phiên local chạy song song), nên
`git pull --rebase` có thể xung đột đúng kiểu đã vá cho hai file kia. Ở đây chỉ ghi ĐÈ
field `heartbeat` của MỘT pipeline, giữ nguyên mọi thứ khác của bản remote mới nhất —
an toàn để gọi lại bao nhiêu lần cũng được (idempotent), và KHÔNG hồi sinh khoá mà phiên
khác đã làm xong (DONE của đúng ca hôm nay ⇒ mã 10, không ghi gì).

VÁ 27/12/2026 — KHOÁ PHẢI CÓ TRÊN MÁY CHỦ THÌ MỚI ĐƯỢC NÓI "ĐÃ ĐẨY" (sự cố 04:05 ngày 24/12):
phiên máy nhà `claim event-scan` (chỉ ghi file trên máy), rồi gọi lệnh này. Bản trên máy chủ
chưa ai ghi RUNNING ⇒ bản cũ BỎ QUA, còn chép đè bản máy chủ lên file trên máy (mất luôn khoá
vừa giành), mà vẫn in "da day nhip tim len remote". Máy chủ quét song song đúng phần đó, đẩy
trước 08 giây, máy nhà gộp vào thì xung đột và kho nằm kẹt. Nay:
  · Khoá có TÊN CHỦ (`phien` trong state.json, xem `state.ma_phien`), nên phân biệt được "khoá
    của mình" với "khoá của máy kia".
  · `giu_khoa()` là phép so-rồi-ghi trên đỉnh máy chủ: hai máy cùng giành thì git chỉ nhận một
    lần đẩy, máy kia làm lại trên đỉnh mới, thấy khoá đã có chủ và nhường. `state.py claim` gọi
    thẳng hàm này, nên giành khoá và đẩy khoá không còn là hai việc rời nhau.
  · Đẩy xong ĐỌC LẠI máy chủ rồi mới kết luận.
  · CHỈ NHƯỜNG KHI CÓ BẰNG CHỨNG máy kia đang giữ hoặc đã xong. Mạng hỏng là mã 1 "chưa xác
    nhận", KHÔNG phải mã nhường, để một lúc trục trặc mạng không làm cả hai máy cùng bỏ quét.

MÃ THOÁT:
    0   khoá/nhịp tim của phiên này đang nằm trên máy chủ (đã đọc lại)
    10  phiên khác đã làm XONG ca này  → dừng, đừng nạp tin
    11  phiên khác đang GIỮ khoá       → dừng, đừng nạp tin
    1   mạng/GitHub trục trặc, CHƯA xác nhận được → đang quét thì quét tiếp, nhịp sau tự đẩy lại
    3   phiên này chưa giành khoá      → chạy `state.py claim <pipeline>` trước
    2   gọi sai cú pháp

CÁCH DÙNG (THAY HẲN `python3 scripts/state.py beat <pipeline>` bằng đúng lệnh này,
không dùng `state.py beat` trần nữa trong phiên CI/local):
    python3 scripts/beat_push.py web-scan
    python3 scripts/beat_push.py event-scan

Bộ test canh: `tests/test-beat-push.py` (có `--tu-kiem`).
"""
import json
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
for _p in (ROOT / ".github" / "scripts", ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import ghi_so_push as gsp  # noqa: E402  (phải chèn sys.path trước)
import state as st  # noqa: E402

STATE_REL = "logs/state.json"

# Một kết nối treo không được giữ phiên quét lại vô hạn (git không có hạn chờ riêng).
os.environ.setdefault("GIT_SSH_COMMAND",
                      "ssh -o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3")
os.environ.setdefault("GIT_HTTP_LOW_SPEED_LIMIT", "1000")
os.environ.setdefault("GIT_HTTP_LOW_SPEED_TIME", "15")

THU_MANG = 3       # số lần thử lại khi `git fetch` hỏng (hàm chung ném lỗi ngay ở lần đầu)
MA_GIU, MA_CHUA_XAC_NHAN, MA_CHUA_GIANH, MA_DA_XONG, MA_CO_CHU = 0, 1, 3, 10, 11


def xet_khoa(entry: dict, phien: str, slot: str, force: bool = False, la_nhip: bool = False):
    """Đọc ô khoá TRÊN MÁY CHỦ, trả (mã, lý do): 0 = được giữ · 10 = đã xong · 11 = của phiên khác."""
    trang_thai = entry.get("lastStatus")
    chu = entry.get("phien")
    if trang_thai == "RUNNING":
        if chu == phien:
            return MA_GIU, "khoa cua phien nay"
        if force:
            return MA_GIU, "cuop khoa bang --force"
        if la_nhip and not chu:
            return MA_GIU, "khoa doi cu khong ghi ten chu"
        tuoi = st.minutes_since(entry.get("heartbeat", ""))
        if st.is_running(entry):
            return MA_CO_CHU, f"phien khac ({chu or 'khong ten'}) dang giu khoa, nhip tim {tuoi or 0:.0f}' truoc"
        song = st.ci_dang_song()
        if song:
            return MA_CO_CHU, f"nhip tim da cu nhung run CI {song[0][0]} con dang chay"
        return MA_GIU, "khoa cu da chet"
    if st.last_success(entry, slot) == st.today():
        return MA_DA_XONG, f"phien khac da xong ca nay luc {entry.get('lastRunAt')}"
    return MA_GIU, "chua ai giu"


def hop_nhat_khoa(pipeline: str, cua_minh: dict, ban_may: dict, ket: dict,
                  force: bool = False, la_nhip: bool = False):
    """Callback ghi khoá của phiên này lên bản MÁY CHỦ mới nhất; `ket` nhận kết luận.

    Gọi lại ở mỗi vòng thử của `day_len_remote`, mỗi lần xét lại từ đầu trên bản mới nhất, nên
    máy kia chen vào giữa chừng thì vòng sau thấy ngay. Chỉ ghi ô của đúng một pipeline.
    """
    def _ghep(p: pathlib.Path) -> None:
        data = st.load_path(p) if p.exists() else {}
        if not data and p.exists() and p.read_text(encoding="utf-8").strip() not in ("", "{}"):
            print(f"⚠️ {STATE_REL} tren may chu HONG JSON — dung ban tren may lam nen", file=sys.stderr)
            data = json.loads(json.dumps(ban_may))
            data.pop(pipeline, None)
        entry = dict(data.get(pipeline) or {})
        ket["ma"], ket["ly_do"] = xet_khoa(entry, cua_minh["phien"], cua_minh["lastSlot"],
                                           force=force, la_nhip=la_nhip)
        if ket["ma"] != MA_GIU:
            return  # để nguyên bản máy chủ, không hồi sinh khoá đã nhả, không giật khoá đang sống
        for k in ("lastRunAt", "lastSlot", "lastStatus", "note", "phien"):
            entry[k] = cua_minh.get(k, "")
        entry["heartbeat"] = st.now_iso()
        data[pipeline] = entry
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return _ghep


def doc_may_chu(pipeline: str):
    """Đọc ô khoá đang nằm trên máy chủ. None = không đọc được (mạng), {} = chưa có ô nào."""
    if gsp._git("fetch", "-q", "origin", "main").returncode != 0:
        return None
    r = gsp._git("show", f"FETCH_HEAD:{STATE_REL}")
    if r.returncode != 0:
        return {}
    try:
        return json.loads(r.stdout).get(pipeline) or {}
    except (ValueError, AttributeError):
        return {}


def _go_commit_chua_day() -> None:
    """Đẩy trượt thì gỡ commit khoá còn nằm trên máy, giữ nguyên file: để lại nó thì lượt
    `pull --rebase` kế tiếp phải phát lại và xung đột, đúng kiểu kho kẹt sáng 24/12."""
    cha = gsp._git("rev-parse", "-q", "--verify", "HEAD~1").stdout.strip()
    dinh = gsp._git("rev-parse", "-q", "--verify", "FETCH_HEAD").stdout.strip()
    doi = gsp._git("diff", "--name-only", "HEAD~1", "HEAD").stdout.split()
    if cha and cha == dinh and doi == [STATE_REL]:   # commit khác (bản tin chưa đẩy) thì không gỡ
        gsp._git("reset", "-q", "--mixed", "FETCH_HEAD")


def giu_khoa(pipeline: str, cua_minh: dict, ban_may: dict = None, force: bool = False,
             la_nhip: bool = False, vong: int = gsp.VONG_MAC_DINH, ngu=None):
    """Đưa khoá của phiên này lên máy chủ rồi ĐỌC LẠI. Trả (mã, lý do), mã theo docstring đầu file."""
    ngu = ngu or time.sleep
    gsp._git("config", "user.name", "claude-scan-ci")
    gsp._git("config", "user.email", "noreply@anthropic.com")
    ket: dict = {}
    loi = ""
    for lan in range(1, THU_MANG + 1):
        try:
            rc = gsp.day_len_remote(
                STATE_REL,
                hop_nhat_khoa(pipeline, cua_minh, ban_may or {}, ket, force=force, la_nhip=la_nhip),
                f"beat: {pipeline} {st.now_iso()}", vong=vong, ngu=ngu, nhan=f"nhip tim {pipeline}",
                hau_qua="Khoa chua toi duoc may chu thi may khac co the quet chong — "
                        "xem tests/test-beat-push.py")
        except RuntimeError as e:
            loi = str(e)[:200]
            print(f"⚠️ lan {lan}/{THU_MANG}: {loi}", file=sys.stderr)
            if lan < THU_MANG:
                ngu(lan * gsp.NGU_GIAY)
            continue
        if ket.get("ma") in (MA_DA_XONG, MA_CO_CHU):
            return ket["ma"], ket["ly_do"]
        if rc == 0:
            break
        _go_commit_chua_day()
        return MA_CHUA_XAC_NHAN, f"khong day duoc khoa sau {vong} vong"
    else:
        return MA_CHUA_XAC_NHAN, f"khong noi duoc may chu: {loi}"

    # ĐỌC LẠI MÁY CHỦ — lời khai "đã đẩy" phải dựa trên thứ máy kia đọc được.
    for lan in range(1, THU_MANG + 1):
        thay = doc_may_chu(pipeline)
        if thay is not None:
            break
        if lan < THU_MANG:
            ngu(lan * gsp.NGU_GIAY)
    if thay is None:
        return MA_CHUA_XAC_NHAN, "day xong nhung khong doc lai duoc may chu"
    if thay.get("lastStatus") == "RUNNING" and thay.get("phien") == cua_minh["phien"]:
        return MA_GIU, f"may chu dang ghi nhip tim {thay.get('heartbeat')}"
    ma, ly_do = xet_khoa(thay, cua_minh["phien"], cua_minh["lastSlot"])
    if ma != MA_GIU:
        return ma, ly_do
    return MA_CHUA_XAC_NHAN, "doc lai may chu KHONG thay khoa cua phien nay"


def beat_and_push(pipeline: str, vong: int = gsp.VONG_MAC_DINH, ngu=None):
    """Nhịp tim giữa phiên. Máy chủ chưa có khoá mà máy này đang giữ thì đẩy luôn khoá lên."""
    # Chụp bản trên máy TRƯỚC khi đụng git: `day_len_remote` chép đè bản máy chủ lên file này.
    ban_may = st.load_path(ROOT / STATE_REL)
    phien = st.ma_phien()
    may = ban_may.get(pipeline) or {}
    if may.get("lastStatus") == "DONE" and st.last_success(may, may.get("lastSlot")) == st.today():
        # Đã gọi `state.py done` mà chưa kịp đẩy: nhịp tim lúc này chép đè mất dấu DONE trên máy.
        return MA_DA_XONG, f"ca nay da ghi xong luc {may.get('lastRunAt')}"
    if may.get("lastStatus") == "RUNNING" and may.get("phien", phien) == phien:
        cua_minh = dict(may, phien=phien)
        cua_minh.setdefault("lastSlot", st.current_slot())
    else:
        # Máy không ghi mình giữ khoá: chỉ còn hợp lệ khi MÁY CHỦ đang ghi khoá tên mình
        # (vd. một lượt `pull`/ghi log vừa chép đè file trên máy).
        thay = doc_may_chu(pipeline)
        if thay is None:
            return MA_CHUA_XAC_NHAN, "khong noi duoc may chu"
        if thay.get("lastStatus") == "RUNNING" and thay.get("phien", phien) == phien:
            cua_minh = dict(thay, phien=phien)
            cua_minh.setdefault("lastSlot", st.current_slot())
        else:
            ma, ly_do = xet_khoa(thay, phien, st.current_slot())
            if ma != MA_GIU:
                return ma, ly_do
            return MA_CHUA_GIANH, f"phien nay chua gianh khoa — chay `state.py claim {pipeline}` truoc"
    return giu_khoa(pipeline, cua_minh, ban_may, la_nhip=True, vong=vong, ngu=ngu)


LOI_NHAN = {
    MA_DA_XONG: "DUNG LAI — {ly_do}. Khong nap tin, khong goi state.py skip/fail.",
    MA_CO_CHU: "DUNG LAI — {ly_do}. Khong nap tin, khong goi state.py skip/fail.",
    MA_CHUA_XAC_NHAN: "TRUOT, CHUA XAC NHAN — {ly_do}. Dang quet thi quet tiep, nhip sau tu day lai.",
    MA_CHUA_GIANH: "TRUOT — {ly_do}.",
}


def main(argv=None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if len(args) != 1 or args[0] not in ("web-scan", "event-scan"):
        print("Dung: python3 scripts/beat_push.py <web-scan|event-scan>", file=sys.stderr)
        return 2
    ma, ly_do = beat_and_push(args[0])
    if ma == MA_GIU:
        print(f"{args[0]}: nhip tim DA LEN may chu ({ly_do})")
    else:
        print(f"{args[0]}: " + LOI_NHAN[ma].format(ly_do=ly_do))
    return ma


if __name__ == "__main__":
    sys.exit(main())
