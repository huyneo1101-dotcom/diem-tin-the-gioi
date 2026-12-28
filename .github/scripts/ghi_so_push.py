#!/usr/bin/env python3
"""GHI SỔ ĐÃ GỬI RỒI PUSH — chịu được HAI workflow ghi cùng lúc.

VÌ SAO CÓ FILE NÀY (sự cố thật sáng 30/07/2026):
`notify-morning.yml` ghi `logs/da-gui-email.json` lúc 21:28:01Z, `notify-email.yml` ghi
lúc 21:28:08Z — CÁCH NHAU 07 GIÂY, cùng một file. Khối lệnh cũ (chép y nhau ở hai
workflow) commit local rồi `git pull --rebase origin main`: rebase phải phát lại commit
của mình lên trên commit của workflow kia, mà hai bên sửa đúng cùng chỗ trong JSON nên
XUNG ĐỘT. Rebase hỏng để repo ở trạng thái rebase dở, nên **cả 5 vòng retry đều chết
tiếp** và chỉ còn `::warning::khong push duoc so da gui`.
Hậu quả đo được: bản tin sáng 30/07 ĐÃ tới tay lúc 04:28 mà sổ trống ⇒ (a) canary ca
`sang` kêu oan và nhắn Telegram cho Huy; (b) hai phiên CI dự phòng (05:00 · 05:37) kết
luận "mất bản tin" rồi chạy lại vòng quét bổ sung tốn token. Đây là hệ quả dây chuyền của
việc gộp `event-scan` vào cùng session sáng (28/07) — trước đó hai bên cách nhau ~4 tiếng
nên không ai thấy lỗi này.

CÁCH VÁ — ĐỪNG REBASE, SỔ LÀ DỮ LIỆU APPEND-ONLY:
hai lần gửi khác nhau là hai DÒNG khác nhau trong `lan_gui`, không phải hai phiên bản
tranh nhau của một dòng. Vì vậy cách hợp nhất đúng không phải giải xung đột văn bản mà là
**lấy sổ mới nhất của remote rồi ghi lại dòng của mình lên đó** (read-modify-write, thử
lại trên đỉnh mới nếu bị chen). Không bao giờ gọi `pull --rebase` ⇒ không bao giờ có
xung đột để mà hỏng.

Việc chia làm HAI PHA, và thứ tự đó là phần quan trọng nhất của bản vá:

  PHA 0 — TÍNH DÒNG, đúng MỘT LẦN, trên ngữ cảnh git NGUYÊN BẢN của phiên mình:
  chạy `so_da_gui.py --ghi` rồi giữ lại **dòng vừa được thêm**. Phải làm trước khi
  đụng tới git, vì `so_da_gui.py` chọn URL bằng `make_docx.pick_items` — hàm này diff
  `index.html` với `HEAD~1`. Tính sau khi đã `reset` sang đỉnh remote là diff với lô của
  PHIÊN KHÁC ⇒ sổ ghi thừa URL không phải của mình, mà **URL vào sổ nghĩa là bản tin sau
  BỎ tin đó** — mất tin, không phải trùng tin.

  PHA 1 — ĐẨY DÒNG ĐÓ LÊN, thử lại trên đỉnh mới nếu bị chen. Mỗi vòng bốn việc:
    1. `fetch`, gộp phần remote vừa đổi vào working tree (`_dong_bo_file_cu`), rồi
       `reset --mixed FETCH_HEAD` — HEAD về đỉnh remote, **giữ phần đang sửa** (`--mixed` chứ không `--hard`: `--hard` kéo cả `index.html` của lô khác về,
       và commit của mình khi đó không còn chỉ chứa file sổ).
    2. `checkout FETCH_HEAD -- logs/da-gui-email.json` — chỉ RIÊNG sổ lấy bản remote mới
       nhất. Đây là dòng giữ lại dòng của workflow kia; bỏ nó là ghi đè mất dòng đó.
    3. append dòng của PHA 0 vào sổ đó (bỏ qua nếu đã có sẵn — nên chạy lại bao nhiêu
       lần cũng KHÔNG nhân đôi dòng).
    4. commit CHỈ file sổ rồi `push HEAD:main`.
  Push bị từ chối = có kẻ chen vào giữa bước 1 và 4 → ngủ rồi vòng lại từ bước 1.

⚠️ PHA 1 KHÔNG cắt bản ghi quá `GIU_NGAY` — việc cắt là của `so_da_gui.ghi_lan_gui`, đã
làm ở PHA 0 và cũng đã làm ở lần ghi của workflow kia. Cùng lắm sổ giữ thêm vài dòng cũ
tới lần ghi kế, mà giữ dư URL cũ chỉ khiến bản tin sau bỏ qua tin cũ — hướng lệch an
toàn, đúng nguyên tắc "thà ghi dư còn hơn ghi thiếu" của chính `so_da_gui.py`. Đừng thêm
luật cắt thứ hai vào đây: hai bộ luật song song chắc chắn lệch.
⚠️ Hết vòng mà chưa push được thì **trả mã ≠ 0**, không trả 0 cho êm: sổ trống là thứ
làm canary kêu oan và làm phiên dự phòng quét lại. Bước workflow vẫn để
`continue-on-error: true` nên job không đỏ, nhưng `::error::` phải hiện ra để lần sau lần
được dấu vết.

Bộ test canh: `tests/test-ghi-so-push.py` (có `--tu-kiem` dựng bản hỏng).
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
SO_REL = "logs/da-gui-email.json"
VONG_MAC_DINH = 5
DAU_DUNG_NHAU = "MAY CHU MOI HON BAN DANG SUA"
NGU_GIAY = 3          # vòng i ngủ i * NGU_GIAY giây — giãn dần để hai workflow lệch nhịp


def _git(*a, kiem=False):
    """Chạy git trong ROOT. Trả CompletedProcess; `kiem=True` thì lỗi là ném."""
    r = subprocess.run(["git", "-C", str(ROOT), *a],
                       capture_output=True, text=True)
    if kiem and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(a)} rc={r.returncode}: "
                           f"{(r.stderr or r.stdout).strip()[:400]}")
    return r


def _ghi_so_bang_script(buoi, chi):
    """Gọi so_da_gui.py --ghi. Tách thành hàm để bộ test thay bằng bản giả."""
    cmd = [sys.executable, str(ROOT / ".github" / "scripts" / "so_da_gui.py"),
           "--ghi", "--buoi", buoi]
    for k in (chi or ()):
        cmd += ["--chi", k]
    r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    if r.stdout.strip():
        print(r.stdout.strip())
    if r.returncode != 0:
        raise RuntimeError(f"so_da_gui.py rc={r.returncode}: "
                           f"{(r.stderr or '').strip()[:400]}")


def _doc_lan_gui():
    p = ROOT / SO_REL
    if not p.exists():
        return []
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d.get("lan_gui") or [] if isinstance(d, dict) else []
    except (ValueError, OSError):
        return []


def _append_dong(dong):
    """Append `dong` vào sổ đang có trên đĩa. Đã có sẵn thì không thêm lại."""
    p = ROOT / SO_REL
    d = {"lan_gui": _doc_lan_gui()}
    if dong not in d["lan_gui"]:
        d["lan_gui"].append(dong)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def _blob_cua(rev, f):
    r = _git("rev-parse", "-q", "--verify", f"{rev}:{f}")
    return r.stdout.strip() if r.returncode == 0 else ""


def _la_du_lieu(f):
    """File mà lô bản tin commit cả cụm (`git add index.html data/ logs/`)."""
    return f == "index.html" or f.startswith(("data/", "logs/"))


def _gop_ba_ban(nen, f):
    """Gộp phần đang sửa dở ở `f` với bản FETCH_HEAD. Trả bytes, hoặc None khi hai bên đụng nhau."""
    ho = _git("cat-file", "-e", f"FETCH_HEAD:{f}")
    if ho.returncode != 0:
        return None                            # remote xoá file mình đang sửa
    with tempfile.TemporaryDirectory() as t:
        ds = [str(ROOT / f)]
        for ten, rev in (("nen", nen), ("ho", "FETCH_HEAD")):
            r = subprocess.run(["git", "-C", str(ROOT), "cat-file", "blob", f"{rev}:{f}"],
                               capture_output=True)
            p = pathlib.Path(t) / ten
            p.write_bytes(r.stdout if r.returncode == 0 else b"")
            ds.append(str(p))
        lenh = ["git", "merge-file", "-p"]
        r = subprocess.run([*lenh, *ds], capture_output=True)
        # nhật ký chỉ nối thêm dòng: hai bên cùng nối thì giữ dòng của cả hai
        if r.returncode != 0 and f.startswith("logs/") and f.endswith((".log", ".md")):
            r = subprocess.run([*lenh, "--union", *ds], capture_output=True)
    if r.returncode != 0:
        return None
    if f.endswith(".json"):
        try:
            json.loads(r.stdout.decode("utf-8"))
        except ValueError:
            return None
    return r.stdout


def _dong_bo_file_cu(nen, rel):
    """TRƯỚC khi HEAD nhảy lên đỉnh remote: đưa mọi file remote vừa đổi theo kịp đỉnh đó.
    Trả danh sách file DỮ LIỆU hai bên cùng sửa mà không gộp được (khi đó CHƯA đụng file nào).

    `nen` là gốc chung của HEAD và FETCH_HEAD.

    VÌ SAO (sự cố 27/11 → 02/12/2026, repo local trên Mac): `reset --mixed` dời HEAD lên
    đỉnh remote nhưng để nguyên working tree. Trên Mac mỗi lần HEAD local đi sau remote thì
    MỌI file remote vừa đổi (index.html, data/analyses.json…) hiện thành "đã sửa" dù không
    ai sửa ⇒ `pull --rebase` bị chặn ⇒ FAIL ⇒ ghi log FAIL lại đi qua đây ⇒ vòng xoáy: quét
    local chết liên tục từ 27/11, đo bằng reflog.

    VÌ SAO PHẢI GỘP (sự cố 28/12/2026 04:14, máy CI): file ĐANG SỬA DỞ trước đây bị bỏ qua,
    trong khi HEAD vẫn nhảy. Phiên quét vừa nạp 41 tin vào index.html chưa commit thì gửi
    nhịp tim; máy nhà đã đẩy sự kiện lúc 04:10. Từ đó git coi index.html cũ là bản sửa trên
    nền MỚI, nên commit bản tin xoá sự kiện của máy nhà mà push vẫn trơn. Luật bất biến:
    HEAD chỉ được nhảy khi working tree đã mang đủ phần remote vừa đổi.

    File ngoài nhóm dữ liệu (mã nguồn ai đó đang sửa trên Mac) mà đụng thì giữ bản đang sửa
    và chỉ kêu: chặn HEAD ở đây là quay lại vòng xoáy 27/11.
    """
    r = _git("diff", "--name-only", "-z", "--no-renames", nen, "FETCH_HEAD", kiem=True)
    lay, xoa, ghi, dung = [], [], [], []
    for f in filter(None, r.stdout.split("\0")):
        if f == rel:
            continue
        p = ROOT / f
        blob_nen, blob_ho = _blob_cua(nen, f), _blob_cua("FETCH_HEAD", f)
        blob_minh = _git("hash-object", "--", f).stdout.strip() if p.is_file() else ""
        if blob_minh == blob_ho:
            continue
        if blob_minh == blob_nen and not (p.exists() and not p.is_file()):
            (lay if blob_ho else xoa).append(f)          # chưa ai sửa → theo bản remote
            continue
        gop = _gop_ba_ban(nen, f) if p.is_file() else None
        if gop is not None:
            ghi.append((p, gop))
        elif _la_du_lieu(f):
            dung.append(f)
        else:
            print(f"⚠️ {f}: may chu vua doi, ban dang sua o may nay duoc giu nguyen — "
                  "gop tay truoc khi commit", file=sys.stderr)
    if dung:
        return dung
    for f in lay:
        _git("checkout", "-q", "FETCH_HEAD", "--", f, kiem=True)
    for f in xoa:
        (ROOT / f).unlink(missing_ok=True)
    for p, nd in ghi:
        p.write_bytes(nd)
        print(f"da gop phan dang sua voi ban may chu: {p.relative_to(ROOT)}")
    return []


def _commit_ngoai_head(rel, tin_nhan):
    """Dựng commit chỉ chứa `rel` ngay trên FETCH_HEAD, KHÔNG đụng HEAD, index, working tree.
    Trả sha, hoặc "" khi file không đổi so với remote."""
    blob = _git("hash-object", "-w", "--path", rel, "--", str(ROOT / rel), kiem=True).stdout.strip()
    if blob == _blob_cua("FETCH_HEAD", rel):
        return ""
    with tempfile.TemporaryDirectory() as t:
        moi = dict(os.environ, GIT_INDEX_FILE=str(pathlib.Path(t) / "index"))

        def g(*a):
            r = subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, env=moi)
            if r.returncode != 0:
                raise RuntimeError(f"git {a[0]} rc={r.returncode}: {r.stderr.strip()[:400]}")
            return r.stdout.strip()
        g("read-tree", "FETCH_HEAD")
        g("update-index", "--add", "--cacheinfo", f"100644,{blob},{rel}")
        return g("commit-tree", g("write-tree"), "-p", "FETCH_HEAD", "-m", tin_nhan)


def day_len_remote(rel, hop_nhat, tin_nhan, vong=VONG_MAC_DINH, ngu=time.sleep,
                   nhan="so da gui",
                   hau_qua="So TRONG se lam canary keu oan va lam phien du phong quet "
                           "lai — xem tests/test-ghi-so-push.py"):
    """PHA 1 dùng chung cho MỌI file append-only: đẩy phần của phiên mình lên `main`.

    `hop_nhat(p)` được gọi SAU khi `p` đã mang bản REMOTE mới nhất; nó ghi phần của phiên
    mình vào đó và **phải idempotent** (chạy lại không nhân đôi), vì mỗi vòng retry gọi lại.

    Dùng chung chứ không chép: `ghi_so_push` (sổ đã gửi JSON) và `scripts/ghi_log_push.py`
    (log ngày dạng text) cùng đi qua đây. Hai bản logic git song song chắc chắn lệch nhau.
    """
    for i in range(1, vong + 1):
        # (1) HEAD về đỉnh remote, GIỮ working tree (xem docstring: vì sao không --hard)
        cu = _git("rev-parse", "-q", "--verify", "HEAD").stdout.strip()
        _git("fetch", "-q", "origin", "main", kiem=True)
        # (1b) working tree phải mang đủ phần remote vừa đổi TRƯỚC khi HEAD nhảy. Không làm được
        # (dữ liệu hai bên đụng nhau, hoặc máy này còn commit chưa đẩy) thì để HEAD đứng yên và
        # đẩy commit dựng riêng: lần push sau của lô bản tin sẽ bị từ chối RA MẶT, không đè câm.
        dung = []
        if cu:
            # kho tải nông không có gốc chung thì lấy HEAD làm nền
            nen = _git("merge-base", cu, "FETCH_HEAD").stdout.strip() or cu
            chua_day = [f for f in _git("diff", "--name-only", "-z", "--no-renames", nen, cu,
                                        kiem=True).stdout.split("\0") if f and f != rel]
            dung = chua_day or _dong_bo_file_cu(nen, rel)
        if dung:
            print(f"⚠️ {DAU_DUNG_NHAU}: {', '.join(dung[:5])}. May nay CHUA theo ban do. Truoc khi "
                  "commit lo tin: lay origin/main lam goc roi chay lai script nap tin.", file=sys.stderr)
        else:
            _git("reset", "-q", "--mixed", "FETCH_HEAD", kiem=True)
        # (2) riêng file đó lấy bản remote mới nhất — chỗ giữ phần của phiên kia
        if _git("checkout", "-q", "FETCH_HEAD", "--", rel).returncode != 0:
            # file chưa từng có trên remote: bỏ bản trong working tree để khỏi nhân dòng
            (ROOT / rel).unlink(missing_ok=True)
        # (3) ghép phần của PHA 0 vào — idempotent
        hop_nhat(ROOT / rel)
        # (4) commit CHỈ file đó rồi push
        if dung:
            _git("reset", "-q", "--", rel)     # bước (2) đưa bản remote vào index, trả lại như cũ
            dinh = _commit_ngoai_head(rel, tin_nhan)
        else:
            _git("add", rel, kiem=True)
            dinh = "" if _git("diff", "--cached", "--quiet").returncode == 0 else "HEAD"
        if not dinh:
            print(f"{nhan} khong doi — khong can commit")
            return 0
        if dinh == "HEAD":
            _git("commit", "-q", "-m", tin_nhan, kiem=True)
        if _git("push", "-q", "origin", f"{dinh}:refs/heads/main").returncode == 0:
            print(f"da push {nhan} (vong {i}/{vong})")
            return 0
        print(f"push lan {i} bi tu choi (co workflow khac vua push) — "
              f"lay ban moi nhat roi ghi lai")
        if i < vong:
            ngu(i * NGU_GIAY)

    print(f"::error::khong push duoc {nhan} sau {vong} vong. {hau_qua}")
    return 1


def ghi_va_push(buoi, chi=None, nhan="", vong=VONG_MAC_DINH,
                ghi_so=None, ngu=time.sleep):
    """Ghi sổ rồi push, chịu được workflow khác ghi cùng lúc.

    Trả 0 = xong (đã push, hoặc sổ không đổi nên không cần push).
    Trả 1 = hết `vong` vòng vẫn chưa push được.
    """
    ghi_so = ghi_so or _ghi_so_bang_script
    _git("config", "user.name", "claude-scan-ci")
    _git("config", "user.email", "noreply@anthropic.com")
    tin_nhan = nhan or f"so: ghi lo tin da gui ({buoi})"

    # ── PHA 0: tính dòng ĐÚNG MỘT LẦN, trên ngữ cảnh git nguyên bản của phiên mình ──
    truoc = _doc_lan_gui()
    ghi_so(buoi, chi)
    them = [x for x in _doc_lan_gui() if x not in truoc]
    if not them:
        print("so khong doi — khong can commit")
        return 0
    dong = them[-1]
    print(f"lan gui nay: buoi {dong.get('buoi')}, {len(dong.get('urls') or [])} URL")

    # ── PHA 1: đẩy dòng đó lên, thử lại trên đỉnh mới nếu bị chen ──
    return day_len_remote(SO_REL, lambda _p: _append_dong(dong), tin_nhan,
                          vong=vong, ngu=ngu)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--buoi", required=True, help="sang | toi | sukien")
    ap.add_argument("--chi", metavar="KIND", action="append",
                    help="chuyển thẳng cho so_da_gui.py (lặp được)")
    ap.add_argument("--nhan", default="", help="commit message")
    ap.add_argument("--vong", type=int, default=VONG_MAC_DINH)
    a = ap.parse_args(argv)
    return ghi_va_push(a.buoi, a.chi, a.nhan, a.vong)


if __name__ == "__main__":
    sys.exit(main())
