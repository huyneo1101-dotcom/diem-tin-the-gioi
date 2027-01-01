#!/usr/bin/env python3
"""CỔNG: log ngày phải hợp nhất kiểu APPEND-ONLY, tuyệt đối KHÔNG `pull --rebase`.

VÌ SAO CÓ FILE NÀY — sự cố thật sáng 02/08/2026:
04 phiên cùng ghi `logs/scan-2026-08-02.log` (CI 03:47 · local 04:30 · lớp vét 04:47 · một
phiên gọi lại). Mỗi phiên append một dòng vào cuối rồi `git pull --rebase` khi push bị từ
chối ⇒ xung đột văn bản ⇒ rebase hỏng ⇒ repo nằm lại ở trạng thái rebase dở. Phiên local
05:30 vào thì chết ngay lệnh đầu tiên: *"Pulling is not possible because you have unmerged
files"*. Repo kẹt như thế thì MỌI phiên sau đều chết ở Bước 1, kể cả phiên tối có hạn chót
gửi 22:00 — và không có tiếng kêu nào ngoài một dòng `fatal`.

Bộ test dựng repo git THẬT (remote bare + 2 clone = 2 phiên) rồi đo hành vi thật.

Chạy:  python3 tests/test-ghi-log-push.py
        python3 tests/test-ghi-log-push.py --tu-kiem
"""
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT_THAT = ROOT / "scripts" / "ghi_log_push.py"
LOG_REL = "logs/scan-2026-08-02.log"
GSP_THAT = ROOT / ".github" / "scripts" / "ghi_so_push.py"
_MA_GSP = None   # tự kiểm: mã ghi_so_push.py bản hỏng (None = bản thật)

# Dấu hiệu SẬP: traceback lọt ra stderr của script đang đo. Mã 1 của Python khi sập trùng mã
# «trượt» nên không phân biệt được bằng mã. `list.append` an toàn khi các ca chạy song song.
SAP = []
DAU_SAP = "Traceback (most recent call last)"


def _git(d, *a, kiem=True):
    r = subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True)
    if kiem and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(a)}: {(r.stderr or r.stdout)[:300]}")
    return r


def _dung_san(t, ma_script=None):
    """remote bare + 2 clone. Mỗi clone mang NGUYÊN CÂY scripts/ + .github/scripts/."""
    t = pathlib.Path(t)
    bare = t / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)

    goc = t / "goc"
    goc.mkdir()
    _git(goc, "init", "-q")
    _git(goc, "config", "user.email", "t@t")
    _git(goc, "config", "user.name", "t")
    (goc / "logs").mkdir()
    (goc / LOG_REL).write_text("[00:00Z] START\n", encoding="utf-8")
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
        noi = ma_script if ma_script is not None else SCRIPT_THAT.read_text(encoding="utf-8")
        (d / "scripts" / "ghi_log_push.py").write_text(noi, encoding="utf-8")
        (d / ".github" / "scripts" / "ghi_so_push.py").write_text(
            _MA_GSP if _MA_GSP is not None else GSP_THAT.read_text(encoding="utf-8"),
            encoding="utf-8")
        clones.append(d)
    return bare, clones[0], clones[1]


def _them_dong(d, dong):
    p = pathlib.Path(d) / LOG_REL
    p.write_text(p.read_text(encoding="utf-8") + dong + "\n", encoding="utf-8")


def _chay(d, nhan="log: thu"):
    r = subprocess.run([sys.executable, str(pathlib.Path(d) / "scripts" / "ghi_log_push.py"),
                        "--file", LOG_REL, "--nhan", nhan],
                       cwd=str(d), capture_output=True, text=True)
    if DAU_SAP in (r.stderr or ""):
        SAP.append(r.stderr.strip().splitlines()[-1])
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def _log_tren_remote(bare):
    return subprocess.run(["git", "-C", str(bare), "show", f"main:{LOG_REL}"],
                          capture_output=True, text=True).stdout


# ─────────────────────────── các ca ───────────────────────────
def ca_01_giu_du_hai_dong(ma=None):
    """CA CHÍNH · hồi quy 02/08: phiên A push trước, phiên B ghi sau → log PHẢI có CẢ HAI."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        _them_dong(B, "[21:41Z] SKIP local 04:30")      # B viết trước, push sau
        _them_dong(A, "[21:38Z] SKIP lop vet 04:47")
        rc, _ = _chay(A, "log: A")
        if rc != 0:
            return False, "phiên A push hỏng"
        rc, out = _chay(B, "log: B")
        if rc != 0:
            return False, f"phiên B push hỏng (rc={rc})\n{out}"
        noi = _log_tren_remote(bare)
        if "SKIP lop vet 04:47" not in noi:
            return False, f"MẤT dòng của phiên A\n{noi}"
        if "SKIP local 04:30" not in noi:
            return False, f"MẤT dòng của phiên B\n{noi}"
    return True, "giữ đủ dòng của cả hai phiên"


def ca_02_khong_nhan_doi(ma=None):
    """PHẢI CHẶN · chạy lại lần hai KHÔNG được nhân đôi dòng (idempotent)."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        _them_dong(A, "[21:38Z] dong cua A")
        _chay(A, "log: A")
        _chay(A, "log: A lan hai")
        noi = _log_tren_remote(bare)
        if noi.count("dong cua A") != 1:
            return False, f"dòng bị nhân {noi.count('dong cua A')} lần\n{noi}"
    return True, "chạy lại không nhân đôi"


def ca_03_khong_bao_gio_ket_rebase(ma=None):
    """PHẢI CHẶN · sau khi bị chen, repo TUYỆT ĐỐI không được nằm lại ở trạng thái rebase dở.

    Đây là thiệt hại thật của sự cố: repo kẹt thì mọi phiên sau chết ở Bước 1.
    """
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        _them_dong(B, "[21:41Z] dong cua B")
        _them_dong(A, "[21:38Z] dong cua A")
        _chay(A, "log: A")
        _chay(B, "log: B")
        for d in (A, B):
            for dau in (".git/rebase-merge", ".git/rebase-apply", ".git/MERGE_HEAD"):
                if (pathlib.Path(d) / dau).exists():
                    return False, f"{pathlib.Path(d).name} còn kẹt ở {dau}"
            r = _git(d, "status", "--porcelain", kiem=False)
            if "UU " in r.stdout:
                return False, f"{pathlib.Path(d).name} còn file unmerged:\n{r.stdout}"
    return True, "không phiên nào kẹt rebase"


def ca_04_pha0_doc_truoc_khi_dung_git(ma=None):
    """PHẢI CHẶN · dòng của phiên mình phải được chụp TRƯỚC `checkout FETCH_HEAD`.

    Đọc sau bước đó là đọc log của phiên KHÁC (bản remote vừa ghi đè lên), phần của mình
    mất sạch mà không lỗi nào — đúng kiểu hỏng câm.
    """
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        _them_dong(A, "[21:38Z] A rieng")
        _chay(A, "log: A")
        _them_dong(B, "[21:41Z] B rieng")
        _chay(B, "log: B")
        noi = _log_tren_remote(bare)
        if "B rieng" not in noi:
            return False, f"dòng của B biến mất — PHA 0 đọc sau khi đã checkout\n{noi}"
    return True, "PHA 0 chụp trước khi đụng git"


def ca_05_khong_ai_chen(ma=None):
    """ĐỐI CHỨNG · không ai chen thì push ngay, không kêu gì."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, _ = _dung_san(t, ma)
        _them_dong(A, "[21:38Z] mot minh")
        rc, out = _chay(A)
        if rc != 0:
            return False, f"rc={rc}\n{out}"
        if "::error::" in out:
            return False, f"kêu oan\n{out}"
        if "mot minh" not in _log_tren_remote(bare):
            return False, "không push được dòng"
    return True, "đường thường chạy trơn"


def ca_06_thieu_file_phai_keu(ma=None):
    """PHẢI KÊU · gọi script khi chưa có file log → mã ≠ 0 + `::error::`, không im."""
    with tempfile.TemporaryDirectory() as t:
        _, A, _ = _dung_san(t, ma)
        (pathlib.Path(A) / LOG_REL).unlink()
        rc, out = _chay(A)
        if rc == 0:
            return False, f"trả 0 cho êm\n{out}"
        if "::error::" not in out:
            return False, f"không in ::error::\n{out}"
    return True, "thiếu file thì kêu"


def ca_07_khong_de_index_html(ma=None):
    """ĐỐI CHỨNG · `--mixed` chứ không `--hard`: index.html đang sửa dở KHÔNG bị đè."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        _them_dong(B, "[21:41Z] cua B")
        _chay(B, "log: B")
        _them_dong(A, "[21:38Z] cua A")
        (pathlib.Path(A) / "index.html").write_text("LO TIN CUA PHIEN A", encoding="utf-8")
        _chay(A, "log: A")
        con = (pathlib.Path(A) / "index.html").read_text(encoding="utf-8")
        if con != "LO TIN CUA PHIEN A":
            return False, f"index.html bị đè: {con!r}"
    return True, "index.html của phiên mình còn nguyên"


def ca_08_tu_choi_file_khong_phai_log(ma=None):
    """PHẢI CHẶN · hồi quy 05/10/2026 04:19: dùng nhầm cho logs/state.json (JSON) ⇒ file hỏng JSON.

    Script ghép theo DÒNG, với file có cấu trúc nó làm hỏng. Phải từ chối: mã ≠ 0 + `::error::`,
    file local và file trên remote KHÔNG bị đụng.
    """
    with tempfile.TemporaryDirectory() as t:
        bare, A, _ = _dung_san(t, ma)
        rel = "logs/state.json"
        goc = '{\n  "claims": {}\n}\n'
        (pathlib.Path(A) / rel).write_text(goc, encoding="utf-8")
        _git(A, "add", rel)
        _git(A, "commit", "-q", "-m", "state")
        _git(A, "push", "-q", "origin", "HEAD:main")
        (pathlib.Path(A) / rel).write_text('{\n  "claims": {"x": 1}\n}\n', encoding="utf-8")
        r = subprocess.run([sys.executable, str(pathlib.Path(A) / "scripts" / "ghi_log_push.py"),
                            "--file", rel, "--nhan", "log: nham"],
                           cwd=str(A), capture_output=True, text=True)
        out = (r.stdout or "") + (r.stderr or "")
        if r.returncode == 0:
            return False, f"nhận file JSON, trả 0\n{out}"
        if "::error::" not in out:
            return False, f"không in ::error::\n{out}"
        tren = subprocess.run(["git", "-C", str(bare), "show", f"main:{rel}"],
                              capture_output=True, text=True).stdout
        if tren != goc:
            return False, f"file trên remote bị đụng:\n{tren}"
    return True, "từ chối file không phải .log, remote nguyên vẹn"


def ca_09_khong_de_file_cu_gia_ban(ma=None):
    """PHẢI CHẶN · hồi quy 27/11→02/12/2026: repo local đi SAU remote, ghi log xong thì
    file remote vừa đổi (index.html) KHÔNG được nằm lại dạng "đã sửa" giả.

    Sự cố thật: `reset --mixed FETCH_HEAD` dời HEAD nhưng để working tree cũ ⇒ index.html
    hiện "đã sửa" ⇒ lượt quét 04:05 hôm sau bị `pull --rebase` chặn ⇒ FAIL ⇒ ghi log FAIL
    lại reset ⇒ vòng xoáy, quét local chết liền 04 ngày. Kèm vế đối chứng: file A đang
    sửa dở thật (sw.js) mà remote cũng đổi thì PHẢI giữ nguyên bản của A.
    """
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        (pathlib.Path(A) / "sw.js").write_text("SW GOC", encoding="utf-8")
        _git(A, "add", "sw.js")
        _git(A, "commit", "-q", "-m", "sw")
        _git(A, "push", "-q", "origin", "HEAD:main")
        _git(B, "pull", "-q", "origin", "main")
        (pathlib.Path(B) / "index.html").write_text("BAN TIN MOI", encoding="utf-8")
        (pathlib.Path(B) / "sw.js").write_text("SW CUA B", encoding="utf-8")
        _git(B, "add", "index.html", "sw.js")
        _git(B, "commit", "-q", "-m", "Cap nhat ban tin")
        _git(B, "push", "-q", "origin", "HEAD:main")
        (pathlib.Path(A) / "sw.js").write_text("SW A DANG SUA", encoding="utf-8")
        _them_dong(A, "[21:38Z] FAIL local")
        rc, out = _chay(A, "log: A")
        if rc != 0:
            return False, f"rc={rc}\n{out}"
        st = _git(A, "status", "--porcelain").stdout
        if "index.html" in st:
            return False, f"index.html nằm lại dạng đã sửa giả:\n{st}"
        con = (pathlib.Path(A) / "index.html").read_text(encoding="utf-8")
        if con != "BAN TIN MOI":
            return False, f"index.html không theo bản remote: {con!r}"
        sw = (pathlib.Path(A) / "sw.js").read_text(encoding="utf-8")
        if sw != "SW A DANG SUA":
            return False, f"đè mất việc dở của A ở sw.js: {sw!r}"
    return True, "file cũ theo remote, việc dở còn nguyên"


def _B_day(B, tep, nd, nhan="Cap nhat su kien"):
    _git(B, "pull", "-q", "origin", "main")
    p = pathlib.Path(B) / tep
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(nd, encoding="utf-8")
    _git(B, "add", tep)
    _git(B, "commit", "-q", "-m", nhan)
    _git(B, "push", "-q", "origin", "HEAD:main")


def _tren_remote(bare, tep):
    return subprocess.run(["git", "-C", str(bare), "show", f"main:{tep}"], capture_output=True,
                          text=True).stdout


def ca_10_dung_do_dang_khong_de_cam(ma=None):
    """CA CHÍNH · sự cố 28/12/2026 04:14: A đang có tin chưa commit trong index.html, B vừa đẩy
    sự kiện vào cùng chỗ, A ghi log. Lô tin A commit sau đó KHÔNG được đẩy trơn lên đè B."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        _B_day(B, "index.html", "GOC + SU KIEN CUA B")
        (pathlib.Path(A) / "index.html").write_text("GOC + 41 TIN CUA A", encoding="utf-8")
        _them_dong(A, "[21:14Z] nhip cua A")
        rc, out = _chay(A)
        if rc != 0 or "nhip cua A" not in _log_tren_remote(bare):
            return False, f"dòng log không lên được remote (rc={rc})\n{out}"
        if "MAY CHU MOI HON BAN DANG SUA: index.html" not in out:
            return False, f"không kêu\n{out}"
        if (pathlib.Path(A) / "index.html").read_text(encoding="utf-8") != "GOC + 41 TIN CUA A":
            return False, "mất phần A đang sửa"
        _git(A, "add", "index.html", "logs")
        _git(A, "commit", "-q", "-m", "Cap nhat ban tin")
        day = _git(A, "push", "-q", "origin", "HEAD:main", kiem=False)
        if day.returncode == 0 or "SU KIEN CUA B" not in _tren_remote(bare, "index.html"):
            return False, "lô tin của A đẩy trơn lên đè mất sự kiện của B"
    return True, "đẩy bị từ chối ra mặt, sự kiện của B còn nguyên"


def ca_11_khac_cho_thi_gop(ma=None):
    """ĐỐI CHỨNG · hai bên sửa hai chỗ khác nhau: tự gộp, lô tin của A đẩy trơn và giữ cả hai."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        nen = [f"dong {i}" for i in range(12)]
        _B_day(B, "index.html", "\n".join(nen) + "\n", "nen")
        _git(A, "pull", "-q", "origin", "main")
        _B_day(B, "index.html", "\n".join(nen[:-1] + ["CUA B"]) + "\n")
        (pathlib.Path(A) / "index.html").write_text("\n".join(["CUA A"] + nen[1:]) + "\n", encoding="utf-8")
        _them_dong(A, "[21:14Z] nhip cua A")
        rc, out = _chay(A)
        _git(A, "add", "index.html")
        _git(A, "commit", "-q", "-m", "Cap nhat ban tin")
        day = _git(A, "push", "-q", "origin", "HEAD:main", kiem=False)
        noi = _tren_remote(bare, "index.html")
        if rc != 0 or day.returncode != 0 or "CUA A" not in noi or "CUA B" not in noi:
            return False, f"rc={rc} đẩy={day.returncode}\n{noi}\n{out}"
    return True, "gộp đủ hai bên"


def ca_12_nhat_ky_khac_giu_du_dong(ma=None):
    """PHẢI CHẶN · hai bên cùng nối dòng vào một nhật ký KHÁC file đang ghi: giữ dòng của cả hai
    (sáng 28/12 mất 02 dòng log của máy nhà)."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        _B_day(B, "logs/loai-tin.md", "nen\n", "nen")
        _git(A, "pull", "-q", "origin", "main")
        _B_day(B, "logs/loai-tin.md", "nen\ndong cua B\n")
        (pathlib.Path(A) / "logs/loai-tin.md").write_text("nen\ndong cua A\n", encoding="utf-8")
        _them_dong(A, "[21:14Z] nhip cua A")
        rc, out = _chay(A)
        _git(A, "add", "logs")
        _git(A, "commit", "-q", "-m", "log")
        _git(A, "push", "-q", "origin", "HEAD:main", kiem=False)
        noi = _tren_remote(bare, "logs/loai-tin.md")
        if rc != 0 or sorted(noi.splitlines()) != ["dong cua A", "dong cua B", "nen"]:
            return False, f"rc={rc}\n{noi}\n{out}"
    return True, "đủ dòng hai bên"


def ca_13_lo_tin_da_commit_chua_day(ma=None):
    """PHẢI CHẶN · A đã commit lô tin nhưng chưa đẩy, B đẩy trước, A ghi log: commit của A phải còn."""
    with tempfile.TemporaryDirectory() as t:
        bare, A, B = _dung_san(t, ma)
        (pathlib.Path(A) / "index.html").write_text("LO TIN CUA A", encoding="utf-8")
        _git(A, "add", "index.html")
        _git(A, "commit", "-q", "-m", "Cap nhat ban tin")
        _B_day(B, "data.txt", "cua B")
        _them_dong(A, "[21:14Z] nhip cua A")
        rc, out = _chay(A)
        if rc != 0 or "nhip cua A" not in _log_tren_remote(bare):
            return False, f"dòng log không lên được (rc={rc})\n{out}"
        if "Cap nhat ban tin" not in _git(A, "log", "--format=%s", "-3").stdout:
            return False, "commit bản tin của A bị gỡ mất"
        if (pathlib.Path(A) / "index.html").read_text(encoding="utf-8") != "LO TIN CUA A":
            return False, "nội dung lô tin của A bị đưa về bản cũ"
    return True, "commit chưa đẩy còn nguyên"


CAC_CA = [
    ("[01] CA CHÍNH · hai phiên ghi cùng log → giữ đủ cả hai dòng", ca_01_giu_du_hai_dong),
    ("[02] PHẢI CHẶN · chạy lại không nhân đôi dòng", ca_02_khong_nhan_doi),
    ("[03] PHẢI CHẶN · không phiên nào kẹt rebase", ca_03_khong_bao_gio_ket_rebase),
    ("[04] PHẢI CHẶN · PHA 0 chụp dòng trước khi đụng git", ca_04_pha0_doc_truoc_khi_dung_git),
    ("[05] ĐỐI CHỨNG · không ai chen thì chạy trơn", ca_05_khong_ai_chen),
    ("[06] PHẢI KÊU · thiếu file log → mã ≠ 0 + ::error::", ca_06_thieu_file_phai_keu),
    ("[07] ĐỐI CHỨNG · index.html không bị đè", ca_07_khong_de_index_html),
    ("[08] PHẢI CHẶN · file không phải .log (state.json) bị từ chối", ca_08_tu_choi_file_khong_phai_log),
    ("[09] PHẢI CHẶN · repo đi sau remote không để lại file đã-sửa giả", ca_09_khong_de_file_cu_gia_ban),
    ("[10] CA CHÍNH · tin chưa commit không đè câm bản máy kia vừa đẩy", ca_10_dung_do_dang_khong_de_cam),
    ("[11] ĐỐI CHỨNG · sửa khác chỗ thì tự gộp", ca_11_khac_cho_thi_gop),
    ("[12] PHẢI CHẶN · nhật ký khác giữ đủ dòng hai bên", ca_12_nhat_ky_khac_giu_du_dong),
    ("[13] PHẢI CHẶN · lô tin đã commit chưa đẩy không bị gỡ", ca_13_lo_tin_da_commit_chua_day),
]


def chay(ma=None, im=False):
    do = []
    for ten, f in CAC_CA:
        try:
            ok, ghi_chu = f(ma)
        except Exception as e:                                  # noqa: BLE001
            ok, ghi_chu = False, f"NGOẠI LỆ: {type(e).__name__}: {e}"
        if not im:
            print(f"  {'✓' if ok else '✗'} {ten}" + (f" — {ghi_chu}" if not ok else ""))
        if not ok:
            do.append(ten)
    return do


BAN_HONG = [
    ("PHA 0 đọc dòng của mình SAU khi đã checkout bản remote",
     "    dong_cua_minh = p.read_text(encoding=\"utf-8\").splitlines()",
     "    dong_cua_minh = []",
     ["[01] CA CHÍNH · hai phiên ghi cùng log → giữ đủ cả hai dòng",
      "[04] PHẢI CHẶN · PHA 0 chụp dòng trước khi đụng git"]),

    ("ghép mà KHÔNG lọc dòng đã có (nhân đôi mỗi vòng)",
     "        them = [d for d in dong_cua_minh if d.strip() and d not in da_co]",
     "        them = [d for d in dong_cua_minh if d.strip()]",
     ["[02] PHẢI CHẶN · chạy lại không nhân đôi dòng"]),

    ("thiếu file log thì trả 0 cho êm",
     '        print(f"::error::khong co file {rel} — phien phai ghi log TRUOC khi goi script nay")\n'
     "        return 2",
     "        return 0",
     ["[06] PHẢI KÊU · thiếu file log → mã ≠ 0 + ::error::"]),

    ("nhận mọi loại file, không chặn đuôi ≠ .log",
     '    if p.suffix != ".log":',
     '    if False:',
     ["[08] PHẢI CHẶN · file không phải .log (state.json) bị từ chối"]),
]

# Bản hỏng của .github/scripts/ghi_so_push.py (hàm dùng chung mà script gọi vào).
BAN_HONG_GSP = [
    ("bỏ bước kéo file cũ theo remote sau reset --mixed (sự cố 27/11)",
     "            dung = chua_day or _dong_bo_file_cu(nen, rel)",
     "            dung = chua_day",
     ["[09] PHẢI CHẶN · repo đi sau remote không để lại file đã-sửa giả",
      "[10] CA CHÍNH · tin chưa commit không đè câm bản máy kia vừa đẩy"]),

    ("kéo theo remote CẢ file đang sửa dở (thành --hard trá hình)",
     "        if blob_minh == blob_nen and not",
     "        if True and not",
     ["[09] PHẢI CHẶN · repo đi sau remote không để lại file đã-sửa giả",
      "[10] CA CHÍNH · tin chưa commit không đè câm bản máy kia vừa đẩy"]),

    ("bỏ qua file dữ liệu đụng nhau rồi vẫn dời HEAD (hành vi cũ, sự cố 28/12)",
     "            dung.append(f)",
     "            pass",
     ["[10] CA CHÍNH · tin chưa commit không đè câm bản máy kia vừa đẩy"]),

    ("không gộp, gặp file đang sửa là coi như đụng",
     "gop = _gop_ba_ban(nen, f) if p.is_file() else None",
     "gop = None",
     ["[11] ĐỐI CHỨNG · sửa khác chỗ thì tự gộp"]),

    ("nhật ký hai bên cùng nối thì không giữ cả hai",
     '"--union", *ds]',
     '"--ours", *ds]',
     ["[12] PHẢI CHẶN · nhật ký khác giữ đủ dòng hai bên"]),

    ("quên commit chưa đẩy của máy này",
     "            dung = chua_day or _dong_bo",
     "            dung = _dong_bo",
     ["[13] PHẢI CHẶN · lô tin đã commit chưa đẩy không bị gỡ"]),
]


# Ca PHẢI CHẶN của chính phép chấm: bản hỏng làm SẬP bộ ca không được tính là «bắt được».
_CHAN = "\nif __name__ == "
BAN_SAP = [
    ("lỗi cú pháp", "log", lambda s: s + "\n(\n"),
    ("nạp module ném lỗi", "log",
     lambda s: s.replace(_CHAN, "\nraise RuntimeError('sap gia')\n" + _CHAN, 1)),
    ("hàm dùng chung ném lỗi", "gsp",
     lambda s: s.replace(_CHAN, "\ndef day_len_remote(*a, **k):\n    raise RuntimeError('sap gia')\n"
                         + _CHAN, 1)),
]


def _cham(dich, ma_nguon, phai_do):
    """«BAT» chỉ khi script chạy được, các ca phải đỏ đều đỏ và KHÔNG phải mọi ca đều đỏ."""
    global _MA_GSP
    try:
        compile(ma_nguon, dich, "exec")
    except SyntaxError as e:
        return "SAP", f"BỘ CA SẬP: {e!r}"
    del SAP[:]
    try:
        if dich == "gsp":
            _MA_GSP = ma_nguon
            do = chay(None, im=True)
        else:
            do = chay(ma_nguon, im=True)
    finally:
        _MA_GSP = None
    if SAP:
        return "SAP", f"BỘ CA SẬP: {SAP[0]}"
    if len(do) == len(CAC_CA):
        return "SAP", "BỘ CA SẬP: MỌI ca đều đỏ, phép thay phá hỏng nền"
    thieu = [c for c in phai_do if c not in do]
    if thieu:
        return "LOT", f"VẪN XANH: {thieu}\n      (đỏ thực tế: {do})"
    return "BAT", f"{len(do)} ca đỏ"


def tu_kiem():
    goc = SCRIPT_THAT.read_text(encoding="utf-8")
    print("Bản ĐÚNG:")
    do = chay()
    if do:
        print(f"\n✗ bản đúng đã có {len(do)} ca không đạt — sửa trước khi tự kiểm")
        return 1

    print("\nBản HỎNG (mỗi bản gỡ đúng một lớp vá):")
    goc_gsp = GSP_THAT.read_text(encoding="utf-8")
    hong = 0
    tat_ca = [(x, "log") for x in BAN_HONG] + [(x, "gsp") for x in BAN_HONG_GSP]
    for (ten, tim, thay, phai_do), dich in tat_ca:
        nguon = goc if dich == "log" else goc_gsp
        if nguon.count(tim) != 1:
            print(f"  ✗ {ten} — chuỗi neo khớp {nguon.count(tim)} chỗ (phải đúng 1)")
            hong += 1
            continue
        ma = nguon.replace(tim, thay)
        sha = hashlib.sha1(ma.encode("utf-8")).hexdigest()[:8]
        ket, chi_tiet = _cham(dich, ma, phai_do)
        if ket != "BAT":
            print(f"  ✗ {ten} [{sha}] — {chi_tiet}")
            hong += 1
        else:
            print(f"  ✓ {ten} [{sha}] — bắt được ({chi_tiet})")
    sap_lot = 0
    for ten, dich, be in BAN_SAP:
        ket, _ = _cham(dich, be(goc if dich == "log" else goc_gsp), BAN_HONG[0][3])
        sap_lot += ket != "SAP"
        print(f"  {'✓' if ket == 'SAP' else '✗'} PHẢI CHẶN · {ten} ⇒ chấm {ket}, mong SAP")
    if hong or sap_lot:
        print(f"\n✗ TỰ KIỂM TRƯỢT: {hong}/{len(tat_ca)} bản hỏng không bị bắt, "
              f"{sap_lot} bản sập bị tính nhầm")
        return 1
    print(f"\n✅ TỰ KIỂM ĐẠT: {len(tat_ca)}/{len(tat_ca)} bản hỏng đều bị bắt")
    return 0


def main(argv):
    if "--tu-kiem" in argv:
        return tu_kiem()
    print(f"Bộ test ghi log push — {len(CAC_CA)} ca")
    do = chay()
    if do:
        print(f"\n✗ {len(do)}/{len(CAC_CA)} ca KHÔNG ĐẠT")
        return 1
    print(f"\n✅ {len(CAC_CA)}/{len(CAC_CA)} ca đạt")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
