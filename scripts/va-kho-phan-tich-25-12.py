#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VÁ KHO BÀI PHÂN TÍCH — đợt rà 25/12/2026 (258 bài có lỗi trên kho 1.450 bài).

Dữ liệu sửa nằm ở `va-kho-phan-tich-25-12.json` cạnh file này. Script áp theo ĐỊA CHỈ BÀI nên
chạy được trên kho mới hơn bản lúc rà: phiên quét 04:00 có thể đã thêm bài, đổi thứ tự.

    python3 scripts/va-kho-phan-tich-25-12.py            # XEM THỬ, không ghi gì
    python3 scripts/va-kho-phan-tich-25-12.py --ap       # ghi data/analyses.json
    python3 scripts/va-kho-phan-tich-25-12.py --kiem     # mã 1 nếu còn việc chưa áp
    python3 scripts/va-kho-phan-tich-25-12.py --tu-kiem  # chứng minh các chốt an toàn còn sống

Bốn chốt an toàn, mỗi chốt có ca trong `--tu-kiem`:
  1. Mỗi dòng sửa mang giá trị CŨ. Ô trong kho đã khác cả cũ lẫn mới (có người sửa sau lúc rà)
     thì KHÔNG đè, chỉ báo «LỆCH».
  2. Chạy lần hai không đổi gì thêm: ô đã bằng giá trị mới thì tính là «đã áp».
  3. Bài trùng chỉ bị xoá khi bản giữ còn trong kho VÀ mọi dữ kiện gộp đã nằm trong bản giữ.
  4. Bài không có ruột mà không viết lại được thì chỉ liệt kê, không xoá: xoá là việc của Huy.

Sau phần sửa theo danh sách, script soi tiếp bài MỚI: nhãn khu vực ngoài danh mục thì quy đổi
bằng đúng bảng của `add_analyses.py`, không quy đổi được hoặc tiêu đề chưa dịch thì báo ra.
"""
import json
import os
import pathlib
import re
import sys
import unicodedata

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import add_analyses  # noqa: E402
import analyses_store  # noqa: E402

REPO = pathlib.Path(os.environ.get("ANALYSES_REPO") or pathlib.Path(__file__).resolve().parent.parent)
DU_LIEU = pathlib.Path(__file__).resolve().with_suffix(".json")


def khoa(url: str) -> str:
    """Khoá so địa chỉ: bỏ giao thức, `www.`, gạch chéo cuối. Chữ có dấu đưa về NFC."""
    u = unicodedata.normalize("NFC", (url or "").strip())
    return re.sub(r"^https?://(www\.)?", "", u, flags=re.I).rstrip("/")


def bang(a, b) -> bool:
    """So hai giá trị, chữ thì so sau khi chuẩn hoá NFC."""
    def c(x):
        return unicodedata.normalize("NFC", json.dumps(x, ensure_ascii=False, sort_keys=True))
    return c(a) == c(b)


def va(kho: list, dl: dict) -> dict:
    """Vá tại chỗ trên `kho`. Trả về báo cáo; `bc["kho"]` là danh sách bài sau khi vá."""
    theo = {}
    for a in kho:
        theo.setdefault(khoa(a.get("url")), a)
    bc = {"ap": [], "da_ap": 0, "lech": [], "mat": [], "xoa": [], "giu_lai": [], "moi_doi": [],
          "moi_sot": []}
    bo = {khoa(g["bo"]) for g in dl["gop"]}
    giu = {khoa(g["giu"]) for g in dl["gop"]}
    hong_giu = set()                       # bản giữ chưa nhận đủ dữ kiện gộp
    for m in dl["muc"]:
        k, bai = khoa(m["url"]), theo.get(khoa(m["url"]))
        if bai is None:
            bc["mat"].append(m)
            continue
        co = bai.get(m["truong"])
        if bang(co, m["moi"]):
            bc["da_ap"] += 1
        elif bang(co, m["cu"]) or (m["cu"] in (None, "") and co in (None, "")):
            bai[m["truong"]] = m["moi"]
            bc["ap"].append(m)
        else:
            bc["lech"].append({**m, "dang_co": co})
            if k in giu and m["loai"] == "GỘP BÀI TRÙNG":
                hong_giu.add(k)

    xoa = set()
    for g in dl["gop"]:
        kb, kg = khoa(g["bo"]), khoa(g["giu"])
        if kb not in theo:
            bc["da_ap"] += 1
        elif kg not in theo:
            bc["giu_lai"].append((g, "bản giữ không còn trong kho"))
        elif kg in hong_giu:
            bc["giu_lai"].append((g, "bản giữ đã bị sửa khác nên chưa nhận dữ kiện gộp"))
        else:
            xoa.add(kb)
            bc["xoa"].append(g)
    ra = [a for a in kho if khoa(a.get("url")) not in xoa]

    # Bài mới nạp sau lúc rà (hoặc ngoài danh sách): chỉ tự đổi khi bảng quy đổi có đáp án rõ.
    for a in ra:
        goc = a.get("region") or ""
        moi, ly_do = add_analyses.quy_khu_vuc(goc)
        if moi is None:
            bc["moi_sot"].append((a, f"khu vực: {ly_do}"))
        elif moi != goc:
            a["region"] = moi
            bc["moi_doi"].append((a, goc, moi))
        if not add_analyses.la_tieng_viet(a.get("title") or ""):
            bc["moi_sot"].append((a, "tiêu đề chưa dịch sang tiếng Việt"))
    ra.sort(key=lambda a: str(a.get("date") or ""), reverse=True)
    bc["kho"] = ra
    assert not (bo & giu), "dữ liệu sai: một bài vừa giữ vừa bỏ"
    return bc


def ghi_so_loai(repo: pathlib.Path, bc: dict, tieu_de: dict) -> None:
    """Ghi địa chỉ và tiêu đề bản trùng vào `logs/loai-tin.md` TRƯỚC khi xoá (luật kho phân tích)."""
    if not bc["xoa"]:
        return
    so = repo / "logs" / "loai-tin.md"
    dong = ["", "## Kho phân tích, đợt vá 25/12/2026: xoá bản trùng, dữ kiện riêng đã gộp vào bản giữ", ""]
    dong += [f"- {tieu_de.get(khoa(g['bo']), '')} ({g['bo']}) → giữ {g['giu']}. Lý do: {g['ly_do']}"
             for g in bc["xoa"]]
    with so.open("a", encoding="utf-8") as f:
        f.write("\n".join(dong) + "\n")


def con_viec(bc: dict) -> bool:
    return bool(bc["ap"] or bc["xoa"] or bc["moi_doi"])


def in_bao_cao(bc: dict, dl: dict, truoc: int, da_ghi: bool) -> None:
    import collections
    dong = "ĐÃ ÁP" if da_ghi else "SẼ ÁP (xem thử)"
    print(f"=== VÁ KHO BÀI PHÂN TÍCH 25/12/2026 — {dong} ===")
    print(f"Kho trước: {truoc} bài · sau: {len(bc['kho'])} bài")
    print(f"Ô được sửa: {len(bc['ap'])} · bài trùng xoá: {len(bc['xoa'])} · "
          f"việc đã áp từ trước: {bc['da_ap']} · tổng dòng trong danh sách: "
          f"{len(dl['muc']) + len(dl['gop'])}")
    for ten, n in collections.Counter(m["loai"] for m in bc["ap"]).most_common():
        print(f"   {n:4d}  {ten}")
    for g in bc["xoa"]:
        print(f"   xoá {g['bo']}\n     giữ {g['giu']}")
    if bc["moi_doi"]:
        print(f"\nBài ngoài danh sách được quy đổi nhãn khu vực: {len(bc['moi_doi'])}")
        for a, cu, moi in bc["moi_doi"]:
            print(f"   «{cu}» → «{moi}» · {a.get('url')}")
    if bc["mat"]:
        cac = sorted({m["url"] for m in bc["mat"]})
        print(f"\n⚠️ KHÔNG CÒN KHỚP — {len(cac)} bài trong danh sách không thấy trong kho:")
        for u in cac:
            print(f"   {u}")
    if bc["lech"]:
        print(f"\n⚠️ LỆCH — {len(bc['lech'])} ô đã bị sửa khác sau lúc rà, giữ nguyên bản trong kho:")
        for m in bc["lech"]:
            print(f"   [{m['truong']}] {m['url']}\n      kho: {str(m['dang_co'])[:110]}\n"
                  f"      định sửa thành: {str(m['moi'])[:110]}")
    if bc["giu_lai"]:
        print(f"\n⚠️ CHƯA XOÁ — {len(bc['giu_lai'])} bản trùng giữ lại:")
        for g, ly_do in bc["giu_lai"]:
            print(f"   {g['bo']} — {ly_do}")
    if bc["moi_sot"]:
        print(f"\n⚠️ CẦN NGƯỜI SỬA — {len(bc['moi_sot'])} chỗ ngoài danh sách:")
        for a, ly_do in bc["moi_sot"]:
            print(f"   {ly_do} · {a.get('title', '')[:80]} · {a.get('url')}")
    con = [c for c in dl["cho_quyet"] if khoa(c["url"]) in {khoa(a.get("url")) for a in bc["kho"]}]
    if con:
        print(f"\nCHỜ HUY QUYẾT giữ hay xoá — {len(con)} bài chỉ có lời giới thiệu, không có thân bài:")
        for c in con:
            print(f"   {c['tieu_de'][:70]} — {c['ly_do']}\n      {c['url']}")


# ─────────────────────────────── tự kiểm ───────────────────────────────
def _bai(url, **k):
    return {"date": "2026-01-01", "region": "Đông Á", "title": "Bài đã dịch", "summary": "s",
            "takeaway": "t", "url": url, **k}


def tu_kiem() -> int:
    dl = {"muc": [{"url": "https://a.org/1/", "truong": "title", "cu": "Old title", "moi": "Tiêu đề mới",
                   "loai": "TIÊU ĐỀ TIẾNG ANH"},
                  {"url": "https://a.org/giu", "truong": "summary", "cu": "ngắn", "moi": "ngắn, thêm dữ kiện",
                   "loai": "GỘP BÀI TRÙNG"}],
          "gop": [{"bo": "https://a.org/bo", "giu": "https://a.org/giu"}], "cho_quyet": []}

    def kho():
        return [_bai("http://www.a.org/1", title="Old title"), _bai("https://a.org/giu", summary="ngắn"),
                _bai("https://a.org/bo", summary="riêng")]

    ca = []
    k = va(kho(), dl)
    ca.append(("áp đủ: đổi tiêu đề dù địa chỉ khác http/www, gộp rồi xoá bản trùng",
               len(k["ap"]) == 2 and len(k["xoa"]) == 1 and len(k["kho"]) == 2))
    k2 = va(k["kho"], dl)
    ca.append(("chạy lần hai không đổi gì", not con_viec(k2) and k2["da_ap"] == 3))
    b = kho(); b[0]["title"] = "Người khác đã sửa"
    k = va(b, dl)
    ca.append(("★ PHẢI CHẶN đè ô đã bị sửa khác", k["kho"][0]["title"] == "Người khác đã sửa"
               and len(k["lech"]) == 1))
    b = kho(); b[1]["summary"] = "bản giữ bị sửa khác"
    k = va(b, dl)
    ca.append(("★ PHẢI CHẶN xoá bản trùng khi bản giữ chưa nhận dữ kiện", not k["xoa"] and len(k["kho"]) == 3))
    b = kho(); del b[1]
    k = va(b, dl)
    ca.append(("★ PHẢI CHẶN xoá bản trùng khi bản giữ đã mất", not k["xoa"] and len(k["mat"]) == 1))
    b = kho() + [_bai("https://a.org/moi", region="Đông Nam Á"),
                 _bai("https://a.org/la", region="Mỹ-Trung / Nga"),
                 _bai("https://a.org/anh", title="NATO After Ankara")]
    k = va(b, dl)
    ca.append(("bài mới: nhãn quy đổi được thì đổi, không rõ hoặc chưa dịch thì báo",
               len(k["moi_doi"]) == 1 and len(k["moi_sot"]) == 2))
    hong = 0
    for ten, dat in ca:
        print(("  ✓ " if dat else "  ✗ ") + ten)
        hong += not dat
    # Dữ liệu thật: mọi giá trị mới phải tự qua được cổng nạp.
    that = json.loads(DU_LIEU.read_text(encoding="utf-8"))
    xau = [m["url"] for m in that["muc"]
           if (m["truong"] == "region" and m["moi"] not in add_analyses.VALID_REGIONS)
           or (m["truong"] == "title" and not add_analyses.la_tieng_viet(m["moi"]))
           or (m["truong"] == "date" and not re.fullmatch(r"\d{4}-\d\d-\d\d", m["moi"]))]
    print(("  ✓ " if not xau else "  ✗ ") + f"dữ liệu thật: {len(that['muc'])} dòng sửa đều hợp lệ {xau or ''}")
    hong += bool(xau)
    print(f"\n{'TỰ KIỂM ĐẠT' if not hong else f'{hong} CA KHÔNG ĐẠT'} ({len(ca) + 1} ca)")
    return 1 if hong else 0


def main() -> int:
    co = set(sys.argv[1:])
    la = co - {"--ap", "--kiem", "--tu-kiem"}
    if la:
        print(f"Cờ lạ: {', '.join(sorted(la))}. Dùng: (trống) xem thử · --ap · --kiem · --tu-kiem")
        return 2
    if "--tu-kiem" in co:
        return tu_kiem()
    dl = json.loads(DU_LIEU.read_text(encoding="utf-8"))
    kho = analyses_store.doc(REPO)
    truoc = len(kho)
    tieu_de = {khoa(a.get("url")): a.get("title", "") for a in kho}
    bc = va(kho, dl)
    ghi = "--ap" in co
    if ghi and con_viec(bc):
        ghi_so_loai(REPO, bc, tieu_de)
        analyses_store.ghi(REPO, bc["kho"])
    in_bao_cao(bc, dl, truoc, ghi)
    if "--kiem" in co:
        return 1 if con_viec(bc) or bc["lech"] or bc["giu_lai"] or bc["moi_sot"] else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
