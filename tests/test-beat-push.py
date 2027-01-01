#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TEST CỔNG "NHỊP TIM PHẢI ĐẨY NGAY LÊN REMOTE" (`scripts/beat_push.py`).

⚠ VÌ SAO CÓ FILE NÀY — sự cố THẬT sáng 19/09/2026 (xem `logs/scan-2026-09-19.log`
dòng `[21:45Z]` và bàn giao trong `HeThong/SO-VIEC-CHO-NGOAI-GIO.md`):
CI claim khoá `web-scan` lúc 04:00 giờ VN, tự nhịp tim (`state.py beat web-scan`) CỤC BỘ
lúc 04:31 và 04:41 nhưng KHÔNG đẩy lên git — commit đẩy gần nhất chỉ dừng ở checkpoint
baseline 04:04. Máy Mac chạy mốc vét 04:36 chỉ đọc được nhịp tim 04:04 qua git, tính ra
32 phút > `LOCK_STALE_MIN` (30'), kết luận CI đã chết rồi GIÀNH KHOÁ trong khi CI vẫn
sống — hai phiên quét chồng, phí ~12 triệu token quy đổi. May CI push bản tin thật xong
trước (04:45) nên không mất tin, nhưng đúng kiểu lỗi "may mắn mới không mất" mà mục 17
CLAUDE.md coi là CHƯA vá.

`scripts/state.py beat <pipeline>` chỉ ghi *state cục bộ* trong container CI — PUSH lên
remote là một lệnh `git` RIÊNG mà prompt CI tự gọi ở chỗ khác. Bản vá `beat_push.py` gộp
cứng hai việc thành MỘT lệnh (tái dùng `ghi_so_push.day_len_remote`, cùng cơ chế
đọc-sửa-ghi-trên-đỉnh-remote đã dùng cho `logs/da-gui-email.json` và log ngày) — "beat mà
quên push" không còn là lỗi có thể mắc.

Đây đúng loại hỏng CÂM của mục 17 CLAUDE.md: `state.py beat` báo "nhip tim @ ..." y hệt dù
có đẩy lên remote hay không — không lỗi nào, không cảnh báo nào, chỉ có máy khác đọc nhầm
heartbeat cũ. Vì vậy ca chính ở đây là ca PHẢI CHẶN đúng sự cố: gọi `beat_push.py` rồi
khẳng định REMOTE (không phải bản cục bộ) thấy nhịp tim mới.

Bộ test dựng repo git THẬT (remote bare + 2 clone = "CI" và "máy khác") rồi đo hành vi
thật, cùng lối với `tests/test-ghi-log-push.py`.

Chạy:
    python3 tests/test-beat-push.py
    python3 tests/test-beat-push.py --tu-kiem   # chứng minh test này BẮT ĐƯỢC lỗi
"""
import concurrent.futures
import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
BEATPUSH_THAT = ROOT / "scripts" / "beat_push.py"
STATE_THAT = ROOT / "scripts" / "state.py"
GSP_THAT = ROOT / ".github" / "scripts" / "ghi_so_push.py"
STATE_REL = "logs/state.json"

# Dấu hiệu SẬP: traceback lọt ra stderr của script đang đo. Mã 1 của Python khi sập trùng mã
# «trượt» nên không phân biệt được bằng mã. `list.append` an toàn khi các ca chạy song song.
SAP = []
DAU_SAP = "Traceback (most recent call last)"


def _git(d, *a, kiem=True):
    r = subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True)
    if kiem and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(a)}: {(r.stderr or r.stdout)[:300]}")
    return r


def _dung_san(t, ma=None):
    """remote bare + 2 clone (A = "CI", B = "máy khác"). Mỗi clone mang cây scripts/ thật, trừ
    file bị tráo bằng `ma` = (tên file trong scripts/, nội dung hỏng) cho --tu-kiem."""
    t = pathlib.Path(t)
    bare = t / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)

    goc = t / "goc"
    goc.mkdir()
    _git(goc, "init", "-q")
    _git(goc, "config", "user.email", "t@t")
    _git(goc, "config", "user.name", "t")
    (goc / "index.html").write_text("GOC", encoding="utf-8")
    _git(goc, "add", "-A")
    _git(goc, "commit", "-q", "-m", "nen")
    _git(goc, "remote", "add", "origin", str(bare))
    _git(goc, "push", "-q", "origin", "HEAD:main")

    clones = []
    for ten in ("A", "B"):
        d = t / ten
        subprocess.run(["git", "clone", "-q", str(bare), str(d)], check=True)
        _git(d, "config", "user.email", f"{ten}@t")
        _git(d, "config", "user.name", ten)
        (d / "scripts").mkdir(parents=True, exist_ok=True)
        (d / ".github" / "scripts").mkdir(parents=True, exist_ok=True)
        shutil.copy2(GSP_THAT, d / ".github" / "scripts" / "ghi_so_push.py")
        for goc_file in (STATE_THAT, BEATPUSH_THAT):
            noi = (ma[1] if ma is not None and ma[0] == goc_file.name
                   else goc_file.read_text(encoding="utf-8"))
            (d / "scripts" / goc_file.name).write_text(noi, encoding="utf-8")
        clones.append(d)
    return bare, clones[0], clones[1]


def _o_cua_gio(gio):
    """Ô (sang/toi) KHỚP với giờ giả. Vá 18/12/2026: `STATE_GIO_GIA` chỉ ghim giờ cho cổng khung
    giờ, còn ô thì `state.py` suy từ ĐỒNG HỒ THẬT (`current_slot`). Khám đêm chạy 21:30-23:00
    nên ô thật là `toi` mà giờ giả 04:00 nằm ngoài khung ô ấy ⇒ claim SKIP mã 12, không có khoá
    nào để nhịp ⇒ 4/6 ca đỏ mỗi đêm, sáng chạy tay lại xanh (sổ giờ: xanh 01-08h, đỏ 21-23h).
    Mốc chia ô đọc từ chính `state.py` (mục 18: một bản gốc), đọc trượt thì NÉM."""
    import ast
    cay = ast.parse(STATE_THAT.read_text(encoding="utf-8"))
    moc = [ast.literal_eval(n.value) for n in cay.body if isinstance(n, ast.Assign)
           and any(isinstance(t, ast.Name) and t.id == "SLOT_SPLIT_HOUR" for t in n.targets)]
    if len(moc) != 1 or not isinstance(moc[0], int):
        raise RuntimeError("không đọc được SLOT_SPLIT_HOUR trong %s" % STATE_THAT)
    return "sang" if int(gio.split(":")[0]) < moc[0] else "toi"


def _env(d, gio="04:00", ci=(), **them):
    """Môi trường của MỘT máy giả: tên chủ khoá riêng theo clone, danh sách run CI giả, không
    dính biến của phiên/CI đang chạy bộ test."""
    env = dict(os.environ, STATE_GIO_GIA=gio, DIEMTIN_MA_PHIEN=f"may-{pathlib.Path(d).name}")
    for k in ("DIEMTIN_PHIEN_TEST", "STATE_LOGS_DIR", "GITHUB_RUN_ID"):
        env.pop(k, None)
    tep = pathlib.Path(d).parent / f"runs-{os.urandom(4).hex()}.json"
    luc = datetime.datetime.now().astimezone() - datetime.timedelta(minutes=10)
    tep.write_text(json.dumps([{"databaseId": i, "startedAt": luc.isoformat()} for i in ci]))
    env["DIEMTIN_CI_RUNS_FILE"] = str(tep)
    env.update(them)
    return env


def _chay(d, *lenh, env=None):
    r = subprocess.run([sys.executable, *map(str, lenh)], cwd=str(d), capture_output=True,
                       text=True, env=env or _env(d), timeout=150)
    if DAU_SAP in (r.stderr or ""):
        SAP.append(r.stderr.strip().splitlines()[-1])
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def _claim(d, pipeline, gio="04:00", **kw):
    return _chay(d, pathlib.Path(d) / "scripts" / "state.py", "claim", pipeline,
                 "--slot", _o_cua_gio(gio), env=_env(d, gio, **kw))


def _claim_khong_day(d, pipeline, gio="04:00"):
    """Giành khoá kiểu CŨ (trước 27/12/2026): chỉ ghi file trên máy, không đẩy."""
    return _claim(d, pipeline, gio, STATE_LOGS_DIR=str(pathlib.Path(d) / "logs"))


def _state_cmd(d, *args, gio="04:00"):
    return _chay(d, pathlib.Path(d) / "scripts" / "state.py", *args, "--slot", _o_cua_gio(gio),
                 env=_env(d, gio))


def _beat_push(d, pipeline, **kw):
    return _chay(d, pathlib.Path(d) / "scripts" / "beat_push.py", pipeline, env=_env(d, **kw))


def _goi_ham(d, dong):
    """Chạy một dòng Python có sẵn `b` = beat_push của clone `d`, in ra mã trả về của hàm."""
    rc, out = _chay(d, "-c", "import sys; sys.path.insert(0, %r)\nimport beat_push as b\n%s"
                    % (str(pathlib.Path(d) / "scripts"), dong))
    return out


def _beat_tran(d, pipeline):
    """`state.py beat` TRẦN — hành vi CŨ trước bản vá (ghi cục bộ, không đẩy)."""
    return _state_cmd(d, "beat", pipeline)


def _commit_push_state(d, msg="log khoa"):
    _git(d, "add", "logs/")
    if _git(d, "diff", "--cached", "--quiet", kiem=False).returncode == 0:
        return  # không đổi gì, khỏi commit rỗng
    _git(d, "commit", "-q", "-m", msg)
    _git(d, "push", "-q", "origin", "HEAD:main")


def _state_tren_remote(bare, t):
    """Đọc `logs/state.json` mới nhất trên remote qua một clone soi riêng."""
    xem = pathlib.Path(t) / f"xem-{os.urandom(3).hex()}"
    subprocess.run(["git", "clone", "-q", str(bare), str(xem)], check=True)
    p = xem / STATE_REL
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def _pull(d):
    _git(d, "fetch", "-q", "origin", "main")
    _git(d, "reset", "-q", "--hard", "FETCH_HEAD")


# ═══════════════════════════════════ các ca ═══════════════════════════════════
def ca_01_chinh_hoi_quy(ma=None):
    """CA CHÍNH · hồi quy 19/09/2026: beat_push phải khiến REMOTE thấy nhịp tim MỚI."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        rc, out = _claim(A, "web-scan")
        if rc != 0:
            return False, f"claim hỏng (rc={rc})\n{out}"
        _commit_push_state(A, "log: claim web-scan")
        truoc = _state_tren_remote(bare, t).get("web-scan", {})
        if truoc.get("lastStatus") != "RUNNING":
            return False, f"remote chưa thấy claim: {truoc}"
        hb_cu = truoc.get("heartbeat")

        time.sleep(1.2)  # đảm bảo now_iso() ra chuỗi khác — độ phân giải là GIÂY
        rc, out = _beat_push(A, "web-scan")
        if rc != 0:
            return False, f"beat_push hỏng (rc={rc})\n{out}"

        sau = _state_tren_remote(bare, t).get("web-scan", {})
        if sau.get("lastStatus") != "RUNNING":
            return False, f"beat_push làm mất trạng thái RUNNING: {sau}"
        if sau.get("heartbeat") == hb_cu:
            return False, (f"REMOTE VẪN THẤY NHỊP TIM CŨ ({hb_cu}) — đúng sự cố 19/09: "
                            f"beat chỉ ghi cục bộ, không tới remote")
        return True, f"remote cập nhật {hb_cu} → {sau.get('heartbeat')}"


def ca_02_doi_chung_beat_tran_khong_toi_remote(ma=None):
    """ĐỐI CHỨNG · `state.py beat` TRẦN (hành vi CŨ) KHÔNG được cập nhật remote —
    chứng minh vì sao phải thay bằng `beat_push.py`, không phải beat_push.py thừa."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        _claim(A, "web-scan")
        _commit_push_state(A, "log: claim web-scan")
        truoc = _state_tren_remote(bare, t).get("web-scan", {})

        time.sleep(1.2)
        rc, _ = _beat_tran(A, "web-scan")
        if rc != 0:
            return False, "state.py beat trần lỗi bất thường"
        sau = _state_tren_remote(bare, t).get("web-scan", {})
        if sau.get("heartbeat") != truoc.get("heartbeat"):
            return False, ("remote lại đổi dù chỉ gọi `beat` trần không push — ca đối "
                            "chứng sai giả định, cần soát lại kịch bản")
        return True, "đúng như dự đoán: beat trần không chạm tới remote"


def ca_03_phai_chan_khong_hoi_sinh_khoa_da_nha(ma=None):
    """PHẢI CHẶN · pipeline đã DONE ở phiên khác rồi thì beat_push KHÔNG được hồi sinh
    heartbeat/RUNNING — tránh một phiên cũ tưởng mình còn giữ khoá."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        _claim(A, "web-scan")
        _commit_push_state(A, "log: claim web-scan")

        _pull(B)
        rc, _ = _state_cmd(B, "done", "web-scan", "xong o phien khac")
        if rc != 0:
            return False, "B không ghi được done"
        _commit_push_state(B, "log: done web-scan (B)")

        # A không biết B đã DONE (A chưa pull) — vẫn gọi beat_push như thường lệ.
        rc, out = _beat_push(A, "web-scan")
        if rc != 10:
            return False, f"phiên khác đã xong mà beat_push không báo dừng (rc={rc}, phải 10)\n{out}"
        sau = _state_tren_remote(bare, t).get("web-scan", {})
        if sau.get("lastStatus") != "DONE":
            return False, f"beat_push đã HỒI SINH khoá đã nhả: {sau}"
        if "heartbeat" in sau:
            return False, f"beat_push gắn lại heartbeat cho pipeline đã DONE: {sau}"
        return True, "giữ nguyên DONE, không hồi sinh khoá"


def ca_04_doi_chung_giu_pipeline_khac(ma=None):
    """ĐỐI CHỨNG · beat_push của web-scan KHÔNG được xoá mất entry event-scan của
    pipeline khác đang nằm trên cùng file `state.json`."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        _claim(A, "web-scan")
        _commit_push_state(A, "log: claim web-scan")

        _pull(B)
        _claim(B, "event-scan")
        _commit_push_state(B, "log: claim event-scan")

        rc, out = _beat_push(A, "web-scan")
        if rc != 0:
            return False, f"beat_push hỏng (rc={rc})\n{out}"
        sau = _state_tren_remote(bare, t)
        if sau.get("event-scan", {}).get("lastStatus") != "RUNNING":
            return False, f"beat_push của web-scan đã LÀM MẤT entry event-scan: {sau}"
        if sau.get("web-scan", {}).get("lastStatus") != "RUNNING":
            return False, f"web-scan tự nhiên biến mất: {sau}"
        return True, "cả hai pipeline còn nguyên trên remote"


def ca_05_phai_keu_pipeline_sai(ma=None):
    """PHẢI KÊU · tên pipeline không hợp lệ → mã ≠ 0, không im lặng chạy bậy."""
    with tempfile.TemporaryDirectory() as t:
        _, A, _ = _dung_san(t, ma)
        rc, out = _beat_push(A, "khong-ton-tai")
        if rc == 0:
            return False, f"trả 0 cho tên pipeline sai\n{out}"
        return True, f"rc={rc}"


def ca_06_doi_chung_chua_tung_claim(ma=None):
    """PHẢI KÊU · chưa từng claim → mã 3, không bịa khoá, và không khai "đã lên máy chủ"
    (trước 27/12/2026 nhánh này trả 0 rồi in "da day nhip tim len remote")."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, _ = _dung_san(t, ma)
        rc, out = _beat_push(A, "web-scan")
        if rc != 3 or "DA LEN" in out:
            return False, f"chưa claim mà không báo trượt (rc={rc}, phải 3)\n{out}"
        sau = _state_tren_remote(bare, t)
        if sau.get("web-scan", {}).get("lastStatus") == "RUNNING":
            return False, f"tự bịa ra khoá RUNNING từ hư không: {sau}"
        return True, "báo trượt, không ghi gì"


def ca_07_khoa_chua_len_may_chu(ma=None):
    """PHẢI CHẶN · đúng sự cố 24/12: khoá event-scan chỉ có trên máy, máy chủ còn SKIP cũ.
    Nhịp tim đầu phải đưa khoá lên thật; máy kia đến sau phải bị từ chối."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        _claim(B, "event-scan")
        _state_cmd(B, "skip", "event-scan", "luot cu")
        _commit_push_state(B, "log: skip")
        _pull(A)
        rc, out = _claim_khong_day(A, "event-scan")
        if rc != 0:
            return False, f"dựng cảnh hỏng (rc={rc})\n{out}"
        rc, out = _beat_push(A, "event-scan")
        sau = _state_tren_remote(bare, t).get("event-scan", {})
        if rc != 0 or sau.get("lastStatus") != "RUNNING" or sau.get("phien") != "may-A":
            return False, f"khoá không lên máy chủ (rc={rc}): {sau}\n{out}"
        rc, out = _claim(B, "event-scan")
        return rc == 11, f"máy kia vẫn giành được khoá (rc={rc})\n{out}"


def ca_08_hai_may_cung_gianh(ma=None):
    """PHẢI CHẶN · hai máy bấm claim CÙNG LÚC → đúng một máy được quét."""
    for _ in range(2):
        with tempfile.TemporaryDirectory() as t:
            bare, A, B = _dung_san(t, ma)
            with concurrent.futures.ThreadPoolExecutor(2) as ex:
                kq = list(ex.map(lambda d: _claim(d, "web-scan"), (A, B)))
            ma_ra = sorted(k[0] for k in kq)
            if ma_ra != [0, 11]:
                return False, f"mã hai máy {ma_ra}, phải [0, 11]\n{kq}"
            thang = "may-A" if kq[0][0] == 0 else "may-B"
            sau = _state_tren_remote(bare, t).get("web-scan", {})
            if sau.get("phien") != thang:
                return False, f"máy được quét ({thang}) không phải chủ khoá trên máy chủ: {sau}"
    return True, "đúng một máy thắng"


def ca_09_nhip_khong_giat_khoa_may_kia(ma=None):
    """PHẢI CHẶN · máy kia đã giữ khoá trên máy chủ, mình chỉ có khoá trên máy → nhịp trả 11."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        _claim_khong_day(A, "web-scan")
        _claim(B, "web-scan")
        rc, out = _beat_push(A, "web-scan")
        sau = _state_tren_remote(bare, t).get("web-scan", {})
        return rc == 11 and sau.get("phien") == "may-B", f"rc={rc} (phải 11), chủ khoá {sau}\n{out}"


def ca_10_may_chu_da_xong(ma=None):
    """PHẢI CHẶN · bản trên máy cũ nên không biết máy kia đã DONE → claim phải trả 10."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        _claim(B, "web-scan")
        _state_cmd(B, "done", "web-scan", "+5 tin")
        _commit_push_state(B, "log: done")
        rc, out = _claim(A, "web-scan")
        sau = _state_tren_remote(bare, t).get("web-scan", {})
        return rc == 10 and sau.get("lastStatus") == "DONE", f"rc={rc} (phải 10), {sau}\n{out}"


def _cat_mang(d):
    _git(d, "remote", "set-url", "origin", str(pathlib.Path(d).parent / "khong-co-that.git"))


def ca_11_mat_mang_khong_cung_bo(ma=None):
    """PHẢI CHẶN · mất đường tới GitHub thì KHÔNG được để cả hai máy cùng bỏ quét. Máy nhà không
    thấy run CI nào → quét; run CI thì luôn quét dù thấy run khác. Và phải KÊU khoá chưa lên."""
    with tempfile.TemporaryDirectory() as t:
        _, A, B = _dung_san(t, ma)
        for d in (A, B):
            _cat_mang(d)
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            nha, ci = ex.map(lambda x: _claim(x[0], "web-scan", **x[1]),
                             ((A, {}), (B, {"ci": (777,), "GITHUB_RUN_ID": "888"})))
        if nha[0] != 0 or ci[0] != 0:
            return False, f"có máy bỏ quét chỉ vì mạng: nhà rc={nha[0]}, CI rc={ci[0]}\n{nha[1]}{ci[1]}"
        return "KHOA CHUA LEN MAY CHU" in nha[1], f"không kêu khoá chưa lên\n{nha[1]}"


def ca_12_mat_mang_ma_ci_dang_chay(ma=None):
    """PHẢI CHẶN · không đẩy được khoá mà GitHub nói run CI đang chạy → máy nhà nhường."""
    with tempfile.TemporaryDirectory() as t:
        _, A, _ = _dung_san(t, ma)
        _cat_mang(A)
        rc, out = _claim(A, "web-scan", ci=(777,))
        return rc == 11, f"rc={rc}, phải 11\n{out}"


def ca_13_mang_chap_chon(ma=None):
    """ĐỐI CHỨNG · mạng rớt vài giây rồi có lại → tự thử lại, khoá vẫn lên máy chủ."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, _ = _dung_san(t, ma)
        giau = bare.with_name("giau.git")
        bare.rename(giau)
        hen = threading.Timer(2.0, lambda: giau.rename(bare))
        hen.start()
        rc, out = _claim(A, "web-scan")
        hen.join()
        sau = _state_tren_remote(bare, t).get("web-scan", {})
        return rc == 0 and sau.get("phien") == "may-A" and "CHUA LEN" not in out, f"rc={rc} {sau}\n{out}"


def ca_14_nhip_mat_mang_roi_co_lai(ma=None):
    """PHẢI KÊU · nhịp giữa phiên mất mạng → mã 1 (không phải mã dừng), khoá trên máy còn
    nguyên; có mạng lại thì nhịp sau lên được."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, _ = _dung_san(t, ma)
        _claim(A, "web-scan")
        _cat_mang(A)
        rc, out = _beat_push(A, "web-scan")
        may = json.loads((A / STATE_REL).read_text(encoding="utf-8"))["web-scan"]
        if rc != 1 or "DA LEN" in out or may.get("lastStatus") != "RUNNING":
            return False, f"rc={rc} (phải 1), trên máy {may}\n{out}"
        _git(A, "remote", "set-url", "origin", str(bare))
        rc, out = _beat_push(A, "web-scan")
        return rc == 0, f"có mạng lại mà nhịp vẫn trượt (rc={rc})\n{out}"


def ca_15_day_bi_tu_choi_khong_de_lai_rac(ma=None):
    """PHẢI CHẶN · máy chủ từ chối mọi lần đẩy → mã 1, và kho trên máy không nằm lại commit
    chưa đẩy (commit đó làm lượt pull --rebase kế tiếp xung đột, kho kẹt)."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, _ = _dung_san(t, ma)
        _claim(A, "web-scan")
        moc = bare / "hooks" / "pre-receive"
        moc.parent.mkdir(exist_ok=True)
        moc.write_text("#!/bin/sh\nexit 1\n")
        moc.chmod(0o755)
        time.sleep(1.1)
        out = _goi_ham(A, "print('MA', b.beat_and_push('web-scan', vong=1)[0])")
        du = _git(A, "rev-list", "--count", "origin/main..HEAD").stdout.strip()
        return "MA 1" in out and du == "0", f"còn {du} commit chưa đẩy\n{out}"


def ca_16_khai_day_xong_ma_may_chu_khong_co(ma=None):
    """PHẢI CHẶN · bước đẩy trả 0 nhưng máy chủ không hề có khoá → đọc lại phải bắt được."""
    with tempfile.TemporaryDirectory() as t:
        _, A, _ = _dung_san(t, ma)
        _claim_khong_day(A, "web-scan")
        out = _goi_ham(A, "b.gsp.day_len_remote = lambda rel, ghep, *a, **k: (ghep(b.ROOT / rel), 0)[1]\n"
                          "print('MA', b.beat_and_push('web-scan')[0])")
        return "MA 1" in out, f"tin lời khai của bước đẩy\n{out}"


def ca_17_sau_done_khong_mat_dau_xong(ma=None):
    """PHẢI CHẶN · đã `done` trên máy mà chưa đẩy → nhịp không được chép đè mất dấu DONE."""
    with tempfile.TemporaryDirectory() as t:
        _, A, _ = _dung_san(t, ma)
        _claim(A, "web-scan")
        _state_cmd(A, "done", "web-scan", "+5 tin")
        rc, out = _beat_push(A, "web-scan")
        may = json.loads((A / STATE_REL).read_text(encoding="utf-8"))["web-scan"]
        return rc == 10 and may.get("lastStatus") == "DONE", f"rc={rc}, trên máy {may}\n{out}"


def ca_18_day_truot_khong_go_ban_tin(ma=None):
    """PHẢI CHẶN · lô tin đã commit chưa đẩy, máy chủ từ chối nhịp tim: bước dọn commit treo
    chỉ được gỡ commit nhịp tim, không được gỡ commit bản tin."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, _ = _dung_san(t, ma)
        _claim(A, "web-scan")
        (A / "index.html").write_text("LO TIN CUA A", encoding="utf-8")
        _git(A, "add", "index.html")
        _git(A, "commit", "-q", "-m", "Cap nhat ban tin")
        moc = bare / "hooks" / "pre-receive"
        moc.parent.mkdir(exist_ok=True)
        moc.write_text("#!/bin/sh\nexit 1\n")
        moc.chmod(0o755)
        time.sleep(1.1)
        out = _goi_ham(A, "print('MA', b.beat_and_push('web-scan', vong=1)[0])")
        con = _git(A, "log", "--format=%s", "-1").stdout.strip()
        return "MA 1" in out and con == "Cap nhat ban tin", f"commit cuối: {con}\n{out}"


CAC_CA = [
    ("[01] CA CHÍNH · hồi quy 19/09 — beat_push phải tới được remote", ca_01_chinh_hoi_quy),
    ("[02] ĐỐI CHỨNG · beat trần (cũ) không tới remote", ca_02_doi_chung_beat_tran_khong_toi_remote),
    ("[03] PHẢI CHẶN · không hồi sinh khoá đã DONE ở phiên khác", ca_03_phai_chan_khong_hoi_sinh_khoa_da_nha),
    ("[04] ĐỐI CHỨNG · không xoá mất pipeline khác trên cùng file", ca_04_doi_chung_giu_pipeline_khac),
    ("[05] PHẢI KÊU · tên pipeline sai → mã lỗi ≠ 0", ca_05_phai_keu_pipeline_sai),
    ("[06] PHẢI KÊU · chưa từng claim thì báo trượt, không bịa khoá", ca_06_doi_chung_chua_tung_claim),
    ("[07] PHẢI CHẶN · sự cố 24/12: khoá chỉ có trên máy phải lên máy chủ", ca_07_khoa_chua_len_may_chu),
    ("[08] PHẢI CHẶN · hai máy cùng giành, đúng một máy quét", ca_08_hai_may_cung_gianh),
    ("[09] PHẢI CHẶN · nhịp không giật khoá máy kia", ca_09_nhip_khong_giat_khoa_may_kia),
    ("[10] PHẢI CHẶN · máy chủ đã xong thì claim trả 10", ca_10_may_chu_da_xong),
    ("[11] PHẢI CHẶN · mất mạng không làm cả hai cùng bỏ quét", ca_11_mat_mang_khong_cung_bo),
    ("[12] PHẢI CHẶN · mất mạng mà CI đang chạy thì nhường", ca_12_mat_mang_ma_ci_dang_chay),
    ("[13] ĐỐI CHỨNG · mạng chập chờn thì tự thử lại", ca_13_mang_chap_chon),
    ("[14] PHẢI KÊU · nhịp mất mạng trả mã 1, có mạng lại thì lên", ca_14_nhip_mat_mang_roi_co_lai),
    ("[15] PHẢI CHẶN · đẩy bị từ chối không để lại commit treo", ca_15_day_bi_tu_choi_khong_de_lai_rac),
    ("[16] PHẢI CHẶN · khai đẩy xong mà máy chủ không có khoá", ca_16_khai_day_xong_ma_may_chu_khong_co),
    ("[17] PHẢI CHẶN · nhịp sau done không xoá dấu xong", ca_17_sau_done_khong_mat_dau_xong),
    ("[18] PHẢI CHẶN · đẩy trượt không gỡ commit bản tin", ca_18_day_truot_khong_go_ban_tin),
]


def _mot_ca(f, ma):
    try:
        return f(ma)
    except Exception as e:                                      # noqa: BLE001
        return False, f"NGOẠI LỆ: {type(e).__name__}: {e}"


def chay(ma=None, im=False, chi=None):
    """Chạy các ca song song (mỗi ca một thư mục tạm riêng). `chi` = chỉ chạy các ca có tên này."""
    do = []
    cac = [c for c in CAC_CA if chi is None or c[0] in chi]
    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        kq = list(ex.map(lambda c: _mot_ca(c[1], ma), cac))
    for (ten, _), (ok, ghi_chu) in zip(cac, kq):
        if not im:
            print(f"  {'✓' if ok else '✗'} {ten}" + (f" — {ghi_chu}" if not ok else ""))
        if not ok:
            do.append(ten)
    return do


# ═══════════════════════ tự kiểm: bản hỏng ═══════════════════════
_C = {ten[1:3]: ten for ten, _ in CAC_CA}
# (tên, file bị tráo, chuỗi neo, chuỗi hỏng, các ca PHẢI đỏ)
BAN_HONG = [
    ("claim chỉ ghi trên máy, không đẩy khoá (hành vi cũ, sự cố 24/12)", "state.py",
     '    if os.environ.get("STATE_LOGS_DIR"):\n        return 0, "bo test, khong day"',
     '    if True:\n        return 0, "bo test, khong day"', ["08", "10"]),
    ("nhịp thấy máy chủ chưa RUNNING thì bỏ qua mà vẫn trả 0 (hành vi cũ)", "beat_push.py",
     '        if ket["ma"] != MA_GIU:\n',
     '        if ket["ma"] != MA_GIU or (la_nhip and entry.get("lastStatus") != "RUNNING"):\n', ["07"]),
    ("ghi cục bộ, không đẩy (sự cố 19/09)", "beat_push.py",
     "            rc = gsp.day_len_remote(\n                STATE_REL,\n"
     "                hop_nhat_khoa(pipeline, cua_minh, ban_may or {}, ket, force=force, la_nhip=la_nhip),",
     "            rc = (lambda rel, ghep, *a, **k: (ghep(ROOT / rel), 0)[1])(\n                STATE_REL,\n"
     "                hop_nhat_khoa(pipeline, cua_minh, ban_may or {}, ket, force=force, la_nhip=la_nhip),",
     ["01"]),
    ("giật khoá đang sống của máy kia", "beat_push.py",
     "        if st.is_running(entry):\n            return MA_CO_CHU,",
     "        if False:\n            return MA_CO_CHU,", ["08", "09"]),
    ("hồi sinh ca đã DONE trên máy chủ", "beat_push.py",
     "    if st.last_success(entry, slot) == st.today():", "    if False:", ["10"]),
    ("ghi đè cả file, mất pipeline khác", "beat_push.py",
     "        data[pipeline] = entry\n", "        data = {pipeline: entry}\n", ["04"]),
    ("mất mạng thì trả mã nhường (cả hai máy cùng bỏ quét)", "beat_push.py",
     '        return MA_CHUA_XAC_NHAN, f"khong noi duoc may chu: {loi}"',
     '        return MA_CO_CHU, f"khong noi duoc may chu: {loi}"', ["11", "14"]),
    ("run CI cũng nhường run khác khi mất mạng", "state.py",
     '                con_song = None if os.environ.get("GITHUB_RUN_ID") else ci_dang_song()',
     "                con_song = ci_dang_song()", ["11"]),
    ("mất mạng thì quét bừa, không hỏi CI còn chạy không", "state.py",
     '                con_song = None if os.environ.get("GITHUB_RUN_ID") else ci_dang_song()',
     "                con_song = None", ["12"]),
    ("không thử lại khi mạng rớt", "beat_push.py",
     "THU_MANG = 3 ", "THU_MANG = 1 ", ["13"]),
    ("để lại commit chưa đẩy", "beat_push.py",
     "        _go_commit_chua_day()\n        return", "        return", ["15"]),
    ("dọn commit treo mà không xem commit đó của ai", "beat_push.py",
     " and doi == [STATE_REL]:", ":", ["18"]),
    ("không đọc lại máy chủ, tin lời khai của bước đẩy", "beat_push.py",
     "        if rc == 0:\n            break\n",
     '        if rc == 0:\n            return MA_GIU, "tin loi khai"\n', ["16"]),
    ("nhịp chép đè dấu DONE trên máy", "beat_push.py",
     '    if may.get("lastStatus") == "DONE" and', "    if False and", ["17"]),
    ("chưa claim mà báo như đã đẩy", "beat_push.py",
     "            return MA_CHUA_GIANH, f", "            return MA_GIU, f", ["06"]),
]


# Ca PHẢI CHẶN của chính phép chấm: bản hỏng làm SẬP bộ ca không được tính là «bắt được».
_CHAN = "\nif __name__ == "
BAN_SAP = [
    ("lỗi cú pháp", "beat_push.py", lambda s: s + "\n(\n"),
    ("nạp module ném lỗi", "state.py",
     lambda s: s.replace(_CHAN, "\nraise RuntimeError('sap gia')\n" + _CHAN, 1)),
    ("hàm được đo ném lỗi", "beat_push.py",
     lambda s: s.replace(_CHAN, "\ndef beat_and_push(*a, **k):\n    raise RuntimeError('sap gia')\n"
                         + _CHAN, 1)),
]


def _cham(tep, ma_nguon, phai_do):
    """«BAT» chỉ khi script chạy được, các ca phải đỏ đều đỏ và KHÔNG phải mọi ca đều đỏ."""
    try:
        compile(ma_nguon, tep, "exec")
    except SyntaxError as e:
        return "SAP", f"BỘ CA SẬP: {e!r}"
    del SAP[:]
    do = chay((tep, ma_nguon), im=True)
    if SAP:
        return "SAP", f"BỘ CA SẬP: {SAP[0]}"
    if len(do) == len(CAC_CA):
        return "SAP", "BỘ CA SẬP: MỌI ca đều đỏ, phép thay phá hỏng nền"
    thieu = [c for c in phai_do if c not in do]
    if thieu:
        return "LOT", f"VẪN XANH: {thieu}"
    return "BAT", f"{len(do)} ca đỏ"


def tu_kiem():
    print("Bản ĐÚNG:")
    del SAP[:]
    do = chay()
    if do:
        print(f"\n✗ bản đúng đã có {len(do)} ca không đạt — sửa trước khi tự kiểm")
        return 1

    print("\nBản HỎNG (mỗi bản gỡ đúng một lớp vá):")
    hong = 0
    for ten, tep, tim, thay, phai_do in BAN_HONG:
        goc = (ROOT / "scripts" / tep).read_text(encoding="utf-8")
        if goc.count(tim) != 1:
            print(f"  ✗ {ten} — chuỗi neo khớp {goc.count(tim)} chỗ (phải đúng 1, mã nguồn "
                  f"đã đổi, sửa lại test)")
            hong += 1
            continue
        ket, chi_tiet = _cham(tep, goc.replace(tim, thay), [_C[c] for c in phai_do])
        if ket != "BAT":
            print(f"  ✗ {ten} — {chi_tiet}")
            hong += 1
        else:
            print(f"  ✓ {ten} — bắt được ({chi_tiet})")
    sap_lot = 0
    for ten, tep, be in BAN_SAP:
        goc = (ROOT / "scripts" / tep).read_text(encoding="utf-8")
        ket, _ = _cham(tep, be(goc), [_C[c] for c in BAN_HONG[0][4]])
        sap_lot += ket != "SAP"
        print(f"  {'✓' if ket == 'SAP' else '✗'} PHẢI CHẶN · {ten} ⇒ chấm {ket}, mong SAP")
    if hong or sap_lot:
        print(f"\n✗ TỰ KIỂM TRƯỢT: {hong}/{len(BAN_HONG)} bản hỏng không bị bắt, "
              f"{sap_lot} bản sập bị tính nhầm")
        return 1
    print(f"\n✅ TỰ KIỂM ĐẠT: {len(BAN_HONG)}/{len(BAN_HONG)} bản hỏng đều bị bắt")
    return 0


def main(argv):
    if "--tu-kiem" in argv:
        return tu_kiem()
    print(f"TEST NHỊP TIM PHẢI ĐẨY NGAY LÊN REMOTE — {len(CAC_CA)} ca")
    print("─" * 78)
    do = chay()
    if do:
        print(f"\n✗ {len(do)}/{len(CAC_CA)} ca KHÔNG ĐẠT")
        return 1
    print(f"\n✅ {len(CAC_CA)}/{len(CAC_CA)} ca đạt")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
