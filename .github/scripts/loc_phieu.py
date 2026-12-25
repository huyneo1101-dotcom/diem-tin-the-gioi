#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lọc phiếu 👍/👎 kéo từ Supabase trước khi ghi `preferences.json`.

Nguyên tắc: KHÔNG tin bất kỳ chữ nào nằm trong phiếu, vì phiên quét tin đọc `preferences.json`.
Phiếu chỉ được dùng để TRA vào dữ liệu của chính trang; chữ ghi ra luôn là chữ của trang.
  · items: tiêu đề phải trùng một tin của trang (so sau NFC), ghi ra tiêu đề của trang;
  · liked: địa chỉ phải trùng một tin của trang, mọi ô chữ lấy từ tin đó;
  · stats: `key` phải có trong danh mục chuyên mục / khu vực / nguồn của trang.

"Dữ liệu của trang" = DATA trong index.html · baomoi-saved.json · data/analyses.json ·
luyen-so-thich.html · và docs/tin-cu-co-phieu.json. File cuối do chính script này giữ: mục
Bị loại tự dọn sau 1-2 ngày, tin cũ cũng bị cắt khỏi index.html, nên phiếu thật của tin đã dọn
sẽ rơi nếu không nhớ lại. Nó giữ (i) tin đã có phiếu, mãi mãi; (ii) tin Bị loại và Báo Mới
trong SO_NGAY_NHO ngày. Chỉ chép từ dữ liệu trang, không bao giờ chép từ phiếu. Đợt gieo đầu
25/12/2026 lấy từ lịch sử git của các file trên.

Không đọc được dữ liệu trang hoặc phiếu → mã 2, KHÔNG ghi gì (giữ `preferences.json` cũ).
Chỉ in số dòng, không in nội dung dòng bị bỏ.

    loc_phieu.py --stats s.json --items i.json --liked l.json [--repo .] [--thu]

Bộ thử: tests/test-loc-phieu.py [--tu-kiem]
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import sys
import unicodedata

SO_NGAY_NHO = 45          # view vote_thich_theo_bai nhìn lại 21 ngày, để dư gấp đôi
KHO_CU = "docs/tin-cu-co-phieu.json"
NGUON_GHI = "supabase vote_stats + vote_items + vote_thich_theo_bai, da loc theo du lieu trang (auto by GitHub Action)"


class LoiDuLieu(RuntimeError):
    """Không đủ dữ liệu để lọc. Ném chứ không trả rỗng: bản không lọc cấm được ghi ra."""


def chuan(s):
    if not isinstance(s, str):
        return ""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s)).strip()


def _doc_json(p):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise LoiDuLieu("không đọc được %s (%s)" % (pathlib.Path(p).name, type(e).__name__))


def _tin(x):
    """Rút một bản ghi của trang về khuôn chung (đúng các ô mà nút 👍 của trang gửi đi)."""
    return {
        "title": chuan(x.get("title") or x.get("text")),
        "url": (x.get("sourceUrl") or x.get("url") or "").strip(),
        "category": chuan(x.get("category")) or ("X/Twitter" if x.get("handle") else ""),
        "region": chuan(x.get("region")),
        "source": chuan(x.get("sourceName") or x.get("handle") or x.get("outlet") or x.get("source")),
    }


def _data_trang(html):
    m = re.search(r"var DATA\s*=\s*(?=\{)", html)
    if not m:
        raise LoiDuLieu("index.html không có var DATA")
    try:
        return json.JSONDecoder().raw_decode(html, m.end())[0]
    except ValueError:
        raise LoiDuLieu("DATA trong index.html không đọc được")


def _trang_luyen(html):
    """100 tin mẫu của luyen-so-thich.html, dạng {c:"…",r:"…",s:"…",t:"…",u:"…"}."""
    o = r'"((?:[^"\\]|\\.)*)"'
    ra = []
    for m in re.finditer(r"\{c:%s,r:%s,s:%s,t:%s" % (o, o, o, o), html):
        c, r, s, t = (json.loads('"%s"' % g) for g in m.groups())
        ra.append({"title": chuan(t), "url": "", "category": chuan(c),
                   "region": chuan(r), "source": chuan(s)})
    return ra


def nap_trang(repo):
    """→ dict {tin, tam, kho, chuyen_muc, khu_vuc, nguon}. Thiếu nguồn bắt buộc thì ném LoiDuLieu."""
    repo = pathlib.Path(repo)
    try:
        html = (repo / "index.html").read_text(encoding="utf-8")
    except (OSError, ValueError) as e:
        raise LoiDuLieu("không đọc được index.html (%s)" % type(e).__name__)
    data = _data_trang(html)
    chinh = (data.get("worldNews") or []) + (data.get("usNews") or [])
    if not chinh:
        raise LoiDuLieu("index.html không có tin nào")
    tho = chinh + (data.get("xNews") or []) + (data.get("analyses") or [])
    for ev in (data.get("exercises") or []) + (data.get("dipEvents") or []):
        tho += ev.get("items") or []
    tam = list(data.get("rejectedNews") or [])
    if (repo / "baomoi-saved.json").exists():
        tam += _doc_json(repo / "baomoi-saved.json").get("items") or []
    if (repo / "data/analyses.json").exists():
        a = _doc_json(repo / "data/analyses.json")
        tho += a if isinstance(a, list) else (a.get("analyses") or a.get("items") or [])
    kho = _doc_json(repo / KHO_CU).get("tin")
    if not isinstance(kho, list):
        raise LoiDuLieu("%s sai khuôn" % KHO_CU)

    tin = [dict(_tin(x), phu=chuan(x.get("_baomoiUrl"))) for x in tho + tam if isinstance(x, dict)]
    luyen = []
    if (repo / "luyen-so-thich.html").exists():
        luyen = _trang_luyen((repo / "luyen-so-thich.html").read_text(encoding="utf-8"))
        if not luyen:
            raise LoiDuLieu("luyen-so-thich.html không đọc được tin nào")
    tin += luyen + kho

    m = re.search(r"var REGIONS\s*=\s*\[(.*?)\n\];", html, re.S)
    vung = {chuan(v) for v in re.findall(r"^\s*\['([^']+)',\s*\[", m.group(1), re.M)} if m else set()
    if not vung:
        raise LoiDuLieu("không đọc được danh mục khu vực trong index.html")
    return {
        "tin": tin, "tam": [_tin(x) for x in tam if isinstance(x, dict)], "kho": kho,
        "chuyen_muc": {t["category"] for t in tin} - {""},
        "khu_vuc": (vung | {"Khác"} | {t["region"] for t in tin}) - {""},
        "nguon": {t["source"] for t in tin} - {""},
    }


def _so(x):
    if isinstance(x, bool) or not isinstance(x, int):
        raise LoiDuLieu("phiếu có ô đếm không phải số nguyên")
    return x


def loc(trang, stats, items, liked):
    """→ (stats, items, liked, tin_co_phieu). Mọi chữ ở ba mảng đầu là chữ của trang."""
    theo_ten, theo_url = {}, {}
    for t in trang["tin"]:
        if t["title"]:
            theo_ten.setdefault(t["title"], t)
        for u in (t["url"], t.get("phu")):
            if u and re.match(r"https?://", u):
                theo_url.setdefault(u, t)
    dm = {"category": trang["chuyen_muc"], "region": trang["khu_vuc"], "source": trang["nguon"]}

    def o(ten, phieu, t):
        """Giá trị danh mục của phiếu nếu trang có, không thì giá trị của chính tin đó."""
        v = chuan(phieu.get(ten))
        return v if v in dm[ten] else (t[ten] or None)

    ra_s = []
    for r in stats:
        k = chuan(r.get("key"))
        if k not in dm.get(r.get("scope"), ()):
            continue
        ra_s.append(dict({c: _so(r.get(c)) for c in ("up", "down", "net", "total")},
                         scope=r["scope"], key=k))

    co_phieu, gop = {}, {}
    giu_items = 0
    for r in items:
        t = theo_ten.get(chuan(r.get("title")))
        if t is None or r.get("sign") not in (1, -1):
            continue
        giu_items += 1
        co_phieu[t["title"]] = t
        k = (int(r["sign"]), t["title"], o("category", r, t), o("region", r, t), o("source", r, t))
        gop[k] = gop.get(k, 0) + _so(r.get("n"))
    ra_i = [{"sign": k[0], "title": k[1], "category": k[2], "region": k[3], "source": k[4], "n": n}
            for k, n in gop.items()]

    ra_l = []
    for r in liked:
        u = r.get("item_id")
        t = theo_url.get(u.strip()) if isinstance(u, str) else None
        if t is None:
            continue
        try:
            khi = datetime.datetime.fromisoformat(str(r.get("updated_at")).replace("Z", "+00:00")).isoformat()
        except ValueError:
            continue
        co_phieu[t["title"]] = t
        ra_l.append({"item_id": u.strip(), "title": t["title"], "category": t["category"] or None,
                     "region": t["region"] or None, "source": t["source"] or None,
                     "n": _so(r.get("n")), "updated_at": khi})
    dem = {"stats": (len(ra_s), len(stats)), "items": (giu_items, len(items)),
           "liked": (len(ra_l), len(liked))}
    return ra_s, ra_i, ra_l, co_phieu, dem


def kho_moi(trang, co_phieu, hom_nay):
    """Kho tin cũ sau lượt này: giữ tin có phiếu, thêm tin tạm hôm nay, bỏ tin tạm quá hạn."""
    han = (hom_nay - datetime.timedelta(days=SO_NGAY_NHO)).isoformat()
    ra = {}
    for t in trang["kho"]:
        if t.get("phieu") or t.get("ngay", "") >= han:
            ra[(t["title"], t["url"])] = dict(t)
    for t in trang["tam"]:
        if t["title"]:
            ra.setdefault((t["title"], t["url"]), dict(t, ngay=hom_nay.isoformat(), phieu=False))
    for t in co_phieu.values():
        k = (t["title"], t["url"])
        cu = ra.get(k) or dict({c: t[c] for c in ("title", "url", "category", "region", "source")},
                               ngay=hom_nay.isoformat())
        ra[k] = dict(cu, phieu=True)
    return sorted(ra.values(), key=lambda t: (t["ngay"], t["title"], t["url"]))


def _ghi(p, obj):
    tam = pathlib.Path(str(p) + ".tam")
    tam.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tam, p)


def main():
    ap = argparse.ArgumentParser()
    for c in ("stats", "items", "liked"):
        ap.add_argument("--" + c, required=True)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--thu", action="store_true", help="chỉ đo, không ghi")
    a = ap.parse_args()
    repo = pathlib.Path(a.repo)
    try:
        phieu = []
        for c in ("stats", "items", "liked"):
            d = _doc_json(getattr(a, c))
            if not isinstance(d, list) or any(not isinstance(r, dict) for r in d):
                raise LoiDuLieu("phiếu %s không phải danh sách dòng" % c)
            phieu.append(d)
        trang = nap_trang(repo)
        stats, items, liked, co_phieu, dem = loc(trang, *phieu)
    except LoiDuLieu as e:
        print("::error::loc_phieu: %s — giữ nguyên preferences.json cũ" % e)
        return 2
    for c, (giu, tong) in dem.items():
        print("%s: giữ %d, bỏ %d" % (c, giu, tong - giu))
    if a.thu:
        return 0
    kho = kho_moi(trang, co_phieu, datetime.datetime.now(datetime.timezone.utc).date())
    if kho != trang["kho"]:
        _ghi(repo / KHO_CU, {"ghiChu": "Do .github/scripts/loc_phieu.py tự giữ, đừng sửa tay", "tin": kho})
    moi = {"stats": stats, "items": items, "liked": liked}
    try:
        cu = _doc_json(repo / "preferences.json")
    except LoiDuLieu:
        cu = {}
    if all(cu.get(k) == v for k, v in moi.items()):
        print("preferences.json không đổi")
    else:
        luc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        _ghi(repo / "preferences.json", dict({"generatedAt": luc, "source": NGUON_GHI}, **moi))
        print("đã cập nhật preferences.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
