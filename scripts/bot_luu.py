#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lưu hội thoại bot + tin đề xuất vào Supabase (bảng `dt_bot_hoi`).

    python3 scripts/bot_luu.py --json /tmp/ban-ghi.json

File JSON là một object:
    {
      "chat_id": "6777454309",
      "ten": "Jay Lâm",
      "cau_hoi": "...",
      "tra_loi": "...",
      "chu_de": ["CNQS Mỹ", "Kinh tế Mỹ"],
      "trong_pham_vi": true,
      "tin_de_xuat": [{"title": "...", "url": "...", "source": "...",
                       "date": "2026-07-27", "ly_do": "..."}]
    }

VÌ SAO SUPABASE CHỨ KHÔNG PHẢI FILE TRONG REPO: repo `diem-tin-the-gioi` là PUBLIC —
lưu câu hỏi của người khác vào repo là công khai với cả internet.

VÌ SAO KHÔNG DÙNG SERVICE KEY: credential mở-toàn-database không được nằm trong GitHub
secret của một repo public. Ghi đi bằng anon key KÈM mã `x-dt-key` (env `DT_BOT_KEY`, cùng
mã ho_so_doc_gia.py dùng) — mã này chỉ mở 3 bảng dt_*.

⛔ TỪ 22/11/2026 INSERT KHÔNG CÒN MỞ TRẦN CHO ANON (RLS `with check (dt_ma_hop_le())`).
Cơ chế gây vấp trước đó: khoá công khai nằm trong mọi app dùng chung kho này, nên người lạ
chèn được dòng tuỳ ý; `tin_de_xuat` của bảng này được phiên quét tin trên máy Mac đọc lại
trong chế độ không hỏi quyền ⇒ chữ người lạ gõ đi thẳng vào một phiên Claude chạy được lệnh.

Key lấy theo thứ tự: biến môi trường `SUPABASE_ANON_KEY` → moi từ các trang trong `NOI_CO_KHOA`
(nó vốn công khai trong đó, không phải bí mật).

⛔ KHÔNG CHỈ TRÔNG VÀO `index.html` (vá 25/12/2026, đừng gỡ chỗ dự phòng). Lượt quét 07/10 cắt nhầm
670 dòng của trang, mất luôn dòng khai khoá, tới 22/11 mới dựng lại. Suốt 46 ngày đó mọi lượt ghi
đều hỏng: hai câu hỏi ngày 17/10 và 13/11 không vào nhật ký, mà job vẫn xanh vì lời dặn cho phép
«lưu hỏng thì đi tiếp». Nay có thêm trang thứ hai mang cùng khoá, và `--kiem-da-luu` để bước sau
của quy trình biết mà báo cho Huy.

    python3 scripts/bot_luu.py --kiem-da-luu     # mã 3 khi số lượt đã lưu ít hơn số lượt hỏi
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = "https://ltmlueqkajqmduoqghdf.supabase.co"
BANG = "dt_bot_hoi"
NOI_CO_KHOA = ("index.html", "luyen-so-thich.html")
SO_DA_LUU = pathlib.Path(os.environ.get("BOT_SO_DA_LUU", "/tmp/bot-luu-xong.txt"))
CAU_HOI = pathlib.Path(os.environ.get("BOT_CAU_HOI", "/tmp/tg-questions.json"))


def anon_key():
    k = os.environ.get("SUPABASE_ANON_KEY", "").strip()
    if k:
        return k
    # Bắt CẢ HAI dạng: publishable key kiểu mới (`sb_publishable_…`, đang dùng) và JWT anon
    # kiểu cũ. Bản đầu chỉ bắt JWT nên không thấy key nào — web đã chuyển sang publishable.
    for mau in (r"sb_publishable_[A-Za-z0-9_-]{10,}",
                r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{40,}\.[A-Za-z0-9_-]{20,}"):
        for ten in NOI_CO_KHOA:
            try:
                m = re.search(mau, (ROOT / ten).read_text(encoding="utf-8"))
            except OSError:
                continue
            if m:
                return m.group(0)
    return ""


def dt_key():
    k = os.environ.get("DT_BOT_KEY", "").strip()
    if k:
        return k
    try:
        return pathlib.Path(os.environ.get("DT_KEY_FILE", "/Users/Huy/Claude/.dt-bot-key")
                            ).read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def ghi(ban_ghi):
    key, ma = anon_key(), dt_key()
    if not key:
        print("Không tìm được anon key (env SUPABASE_ANON_KEY hoặc trong "
              f"{', '.join(NOI_CO_KHOA)}).",
              file=sys.stderr)
        return 1
    if not ma:
        print("Thiếu mã DT_BOT_KEY — bảng dt_bot_hoi đã khoá chiều ghi (22/11/2026).",
              file=sys.stderr)
        return 1
    # curl chứ không phải urllib: máy Huy có cert chèn giữa làm urllib trượt
    # CERTIFICATE_VERIFY_FAILED (xem scripts/tg_api.py). Đi cùng một đường cho nhất quán.
    p = subprocess.run(
        ["curl", "-sS", "--max-time", "30", "-X", "POST", f"{URL}/rest/v1/{BANG}",
         "-H", f"apikey: {key}", "-H", f"Authorization: Bearer {key}",
         "-H", f"x-dt-key: {ma}",
         "-H", "Content-Type: application/json",
         "-H", "Prefer: return=minimal",
         "-w", "\n@@%{http_code}",
         "-d", json.dumps(ban_ghi, ensure_ascii=False)],
        capture_output=True, text=True)
    out = (p.stdout or "").strip()
    ma = out.rsplit("@@", 1)[-1] if "@@" in out else "?"
    if ma.startswith("2"):
        print(f"Đã lưu vào Supabase ({BANG}).")
        try:
            with SO_DA_LUU.open("a", encoding="utf-8") as so:
                so.write("1\n")
        except OSError as e:
            print(f"Không ghi được {SO_DA_LUU}: {e}", file=sys.stderr)
        return 0
    print(f"Lưu Supabase HỎNG (HTTP {ma}): {out[:300]} {p.stderr[:200]}", file=sys.stderr)
    return 1


def kiem_da_luu():
    """Mã 0 khi mọi lượt hỏi của phiên này đã vào nhật ký, mã 3 khi thiếu. Chỉ in SỐ, không in chữ."""
    try:
        hoi = len(json.loads(CAU_HOI.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        hoi = 0
    try:
        luu = len(SO_DA_LUU.read_text(encoding="utf-8").split())
    except OSError:
        luu = 0
    print(f"Nhật ký câu hỏi: {luu}/{hoi} lượt đã lưu.")
    return 0 if luu >= hoi else 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", metavar="PATH", help="file JSON chứa bản ghi cần lưu")
    ap.add_argument("--kiem-da-luu", action="store_true",
                    help="so số lượt đã lưu với số lượt hỏi của phiên này")
    args = ap.parse_args()
    if args.kiem_da_luu:
        return kiem_da_luu()
    if not args.json:
        ap.error("cần --json PATH hoặc --kiem-da-luu")
    try:
        bg = json.loads(pathlib.Path(args.json).read_text(encoding="utf-8"))
    except Exception as e:
        print(f"Không đọc được {args.json}: {e}", file=sys.stderr)
        return 1
    if not bg.get("chat_id") or not bg.get("cau_hoi"):
        print("Thiếu chat_id hoặc cau_hoi.", file=sys.stderr)
        return 1
    # Chỉ giữ đúng các cột có thật — thừa khoá là Supabase trả 400 và mất cả bản ghi.
    cot = ("chat_id", "ten", "cau_hoi", "tra_loi", "chu_de", "trong_pham_vi", "tin_de_xuat")
    return ghi({k: bg[k] for k in cot if k in bg})


if __name__ == "__main__":
    sys.exit(main())
