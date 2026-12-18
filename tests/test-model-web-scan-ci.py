#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TEST CỔNG "claude-web-scan.yml PHẢI KHAI --model sonnet Ở MỌI LỆNH claude -p".

VÌ SAO CÓ FILE NÀY: CI không đọc ~/.claude/settings.json của máy nên lệnh `claude -p` không
khai model sẽ lấy model mặc định của gói (nhiều khả năng Opus). Phiên quét 04:00 chạy tới 700
lượt, là chỗ ăn hạn mức lớn nhất sáng sớm. Quét theo playbook là việc theo khuôn nên chạy
Sonnet (mục 23 CLAUDE.md). Gỡ cờ này là hỏng câm: bản tin vẫn ra, chỉ có hạn mức cạn nhanh hơn.

Chạy:
    python3 tests/test-model-web-scan-ci.py
    python3 tests/test-model-web-scan-ci.py --tu-kiem   # chứng minh test này BẮT ĐƯỢC lỗi
"""
import pathlib
import re
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
YML_THAT = HERE.parent / ".github" / "workflows" / "claude-web-scan.yml"

# Mọi dòng LỆNH bắt đầu bằng `claude -p` (bỏ dòng chú thích và dòng echo). Không ghim số lượng:
# từ vá 06/12/2026 (a26d55b) lệnh nằm trong hàm chay_quet() gọi hai lần (chính + thử lại khi lỗi
# mạng, không thử lại khi hết hạn mức), nên chỉ còn 01 dòng lệnh dù vẫn chạy tối đa hai lượt.
LENH_CLAUDE = re.compile(r'^[ \t]*claude -p\b[^\n]*', re.MULTILINE)


def kiem_tra(duong_yml: pathlib.Path) -> list[str]:
    if not duong_yml.exists():
        return [f"không thấy file {duong_yml}"]
    noi_dung = duong_yml.read_text(encoding="utf-8")
    lenh = LENH_CLAUDE.findall(noi_dung)
    if not lenh:
        return ["không tìm thấy lệnh `claude -p \"$(cat $PROMPT_FILE)\"` nào, test cần sửa theo mã nguồn mới"]
    loi = []
    # Thiếu cờ ở BẤT KỲ lệnh nào là hỏng, bất kể có bao nhiêu lệnh.
    for i, l in enumerate(lenh, 1):
        if "--model sonnet" not in l:
            loi.append(f"lệnh claude -p thứ {i} thiếu `--model sonnet`")
    return loi


def tu_kiem() -> int:
    print("TỰ KIỂM: dựng bản đã gỡ --model sonnet, cổng phải ĐỎ")
    goc = YML_THAT.read_text(encoding="utf-8")
    ca = {
        "gỡ cờ ở MỌI lệnh": goc.replace(" --model sonnet", ""),
        "gỡ cờ ở riêng lệnh cuối": goc[::-1].replace(" --model sonnet"[::-1], "", 1)[::-1],
        "thêm lệnh claude -p mới thiếu cờ": goc + "\n          claude -p \"$(cat $PROMPT_FILE)\" --max-turns 5\n",
        "thêm lệnh claude -p mới sai model": goc + "\n          claude -p \"x\" --model opus\n",
    }
    ket = 0
    for ten, hong in ca.items():
        d = pathlib.Path(tempfile.mkdtemp(prefix="web-scan-model-hong-"))
        p = d / "claude-web-scan.yml"
        p.write_text(hong, encoding="utf-8")
        loi = kiem_tra(p)
        ok = bool(loi) and hong != goc
        print(f"  {'✓' if ok else '✗'} {ten}: {loi or 'KHÔNG BẮT ĐƯỢC GÌ'}")
        ket |= 0 if ok else 1
    print("✓ tự kiểm đạt" if not ket else "✗ TỰ KIỂM THẤT BẠI")
    return ket


def main() -> int:
    if "--tu-kiem" in sys.argv:
        return tu_kiem()
    loi = kiem_tra(YML_THAT)
    if loi:
        print("✗ HỎNG:")
        for l in loi:
            print(f"  - {l}")
        return 1
    print("✓ đạt: mọi lệnh claude -p của claude-web-scan.yml đều khai --model sonnet.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
