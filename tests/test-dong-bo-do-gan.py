#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bộ ca của `scripts/dong_bo_do_gan.py`. `--tu-kiem` thêm bước dựng bản mã hỏng.

Chỉ dùng tệp tạm, không đụng bản thật; bản gốc giả là một file .py nhỏ mang `BANG_TANG`.
"""
import contextlib
import importlib.util
import io
import json
import pathlib
import sys
import tempfile

NGUON = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "dong_bo_do_gan.py"


def goc(*hang):
    dong = "".join(f"    ({t!r}, {d}, 'Mỹ', 'web', True, 'x'),\n" for t, d in hang)
    return "raise SystemExit('bản gốc KHÔNG được chạy')\nBANG_TANG = [\n" + dong + "]\n"


HAI = (("Hãng A", 1), ("Hãng B", 2))


def chay(mod, tam, noi_dung_goc, sua_repo=None):
    """Sinh từ HAI, rồi đổi bản gốc / bản repo, trả (mã kiem, mã sinh lại, repo có đổi không)."""
    mod.BAN_GOC = tam / "goc.py"
    mod.BAN_TRONG_REPO = tam / "repo.json"
    mod.BAN_GOC.write_text(goc(*HAI), encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        assert mod.sinh() == 0
        if noi_dung_goc is None:
            mod.BAN_GOC.unlink()
        else:
            mod.BAN_GOC.write_text(noi_dung_goc, encoding="utf-8")
        if sua_repo:
            d = json.loads(mod.BAN_TRONG_REPO.read_text(encoding="utf-8"))
            sua_repo(d)
            mod.BAN_TRONG_REPO.write_text(json.dumps(d), encoding="utf-8")
        truoc = mod.BAN_TRONG_REPO.read_text(encoding="utf-8")
        ma = mod.kiem()
        ma_sinh = mod.sinh()
    return ma, ma_sinh, mod.BAN_TRONG_REPO.read_text(encoding="utf-8") != truoc


def sua_tay(d):
    d["hang"][0]["do_gan"] = 4


# (số, tên, bản gốc mới, sửa bản repo, mã kiem mong, mã sinh mong hoặc None)
CA = [
    (1, "cho qua: khớp bản gốc", goc(*HAI), None, 0, 0),
    (2, "PHẢI CHẶN: bản gốc bỏ một hãng", goc(HAI[0]), None, 1, 0),
    (3, "PHẢI CHẶN: bản gốc đổi độ gần", goc(HAI[0], ("Hãng B", 3)), None, 1, 0),
    (4, "PHẢI CHẶN: bản repo bị sửa tay", goc(*HAI), sua_tay, 1, 0),
    (5, "không đo được: vắng bản gốc", None, None, 2, 2),
    (6, "PHẢI CHẶN: bản gốc mất bảng", "KHAC = 1\n", None, 2, 2),
    (7, "PHẢI CHẶN: bảng rỗng", "BANG_TANG = []\n", None, 2, 2),
]


def bo_ca(duong, dem):
    spec = importlib.util.spec_from_file_location(f"dbdg_{dem}", duong)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    hong = []
    for so, _ten, moi, sua, mong, mong_sinh in CA:
        with tempfile.TemporaryDirectory() as t:
            try:
                ma, ma_sinh, doi = chay(mod, pathlib.Path(t), moi, sua)
                dat = ma == mong and ma_sinh == mong_sinh and not (mong_sinh == 2 and doi)
            except BaseException:
                dat = False
        if not dat:
            hong.append(so)
    return hong


# (tên, chuỗi neo, chuỗi thay, ca phải đỏ)
BAN_HONG = [
    ("lệch mà vẫn báo khớp", "if dau_goc != dau_repo:", "if False:", 2),
    ("bỏ soát bản repo sửa tay", "if dau_tinh_lai != dau_repo:", "if False:", 4),
    ("nhận bảng rỗng", "if not hang:", "if False:", 7),
    ("mất bảng coi như khớp", 'return 2\n    if kq is None:\n        # Không đo được',
     'return 0\n    if kq is None:\n        # Không đo được', 6),
]


def main():
    hong = bo_ca(NGUON, 0)
    for so, ten, *_ in CA:
        print(f"  {'✗' if so in hong else '✓'} {so:02d} {ten}")
    if hong:
        print(f"TRƯỢT ca {hong}")
        return 1
    if "--tu-kiem" in sys.argv:
        src, loi = NGUON.read_text(encoding="utf-8"), 0
        for i, (ten, neo, thay, ca) in enumerate(BAN_HONG, 1):
            if src.count(neo) != 1:
                print(f"  ✗ bản hỏng «{ten}»: neo khớp {src.count(neo)} chỗ")
                loi += 1
                continue
            with tempfile.TemporaryDirectory() as t:
                f = pathlib.Path(t) / "ban_hong.py"
                f.write_text(src.replace(neo, thay), encoding="utf-8")
                bat = ca in bo_ca(f, i)
            print(f"  {'✓' if bat else '✗'} bản hỏng «{ten}» → ca {ca:02d} {'đỏ' if bat else 'VẪN XANH'}")
            loi += not bat
        if loi:
            return 1
    print("ĐẠT")
    return 0


if __name__ == "__main__":
    sys.exit(main())
