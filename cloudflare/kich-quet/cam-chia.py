#!/usr/bin/env python3
"""Nạp chìa khoá GitHub cho đồng hồ hẹn giờ Cloudflare `diemtin-kich-quet`.

    python3 /Users/Huy/Claude/diem-tin-the-gioi/cloudflare/kich-quet/cam-chia.py

Script mở trang tạo chìa (điền sẵn tên + quyền), chờ dán chìa vào ô ẩn, THỬ THẬT rồi mới
nạp lên Cloudflare, cuối cùng hỏi lại chính đồng hồ xem chìa đã sống chưa. Không in chìa ra.
Chìa chỉ cần đúng một quyền: Actions (Read and write) trên kho diem-tin-the-gioi.
"""
import getpass
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

REPO = "huyneo1101-dotcom/diem-tin-the-gioi"
WORKER_URL = "https://diemtin-kich-quet.trien-khai.workers.dev/"
THU_MUC = os.path.dirname(os.path.abspath(__file__))
TRANG_TAO = ("https://github.com/settings/personal-access-tokens/new"
             "?name=diemtin-kich-quet-cloudflare"
             "&description=Dong+ho+Cloudflare+bam+quet+Diem+Tin+luc+4h+sang"
             "&target_name=huyneo1101-dotcom&expires_in=366&actions=write")
WRANGLER = next((p for p in ("/opt/homebrew/bin/wrangler", "/usr/local/bin/wrangler")
                 if os.path.exists(p)), "wrangler")


def goi(url, token, method="GET", body=None):
    req = urllib.request.Request(url, method=method, data=body, headers={
        "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
        "User-Agent": "diemtin-cam-chia", "X-GitHub-Api-Version": "2022-11-28"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def main():
    print("1) Đang mở trang tạo chìa GitHub (đã điền sẵn tên và quyền Actions).")
    print("   Ở mục Repository access chọn: Only select repositories → diem-tin-the-gioi")
    print("   Kéo xuống bấm Generate token, rồi bấm nút copy cạnh chìa.\n")
    subprocess.run(["open", TRANG_TAO])
    tok = getpass.getpass("2) Dán chìa vào đây rồi Enter (chữ sẽ không hiện): ").strip()
    if not tok.startswith("github_pat_"):
        sys.exit("✘ Chìa phải bắt đầu bằng github_pat_ (loại fine-grained). Chạy lại script.")
    print(f"   nhận chìa dài {len(tok)} ký tự")

    print("3) Thử chìa với GitHub…")
    st = goi(f"https://api.github.com/repos/{REPO}/actions/workflows/claude-web-scan.yml", tok)
    if st != 200:
        sys.exit(f"✘ Chìa không đọc được kho Điểm Tin (HTTP {st}). Kiểm lại mục Repository access.")
    # Thử quyền BẤM mà không chạy gì thật: bấm vào nhánh không tồn tại.
    # Có quyền -> 422 (nhánh không có); thiếu quyền -> 403.
    st = goi(f"https://api.github.com/repos/{REPO}/actions/workflows/harvest-ci.yml/dispatches",
             tok, "POST", json.dumps({"ref": "khong-co-nhanh-nay-thu-quyen"}).encode())
    if st == 403:
        sys.exit("✘ Chìa thiếu quyền Actions: Read and write. Tạo lại chìa, chọn đúng quyền đó.")
    if st != 422:
        sys.exit(f"✘ Thử quyền bấm ra kết quả lạ (HTTP {st}) — chưa nạp gì, báo lại cho Claude.")
    print("   ✅ chìa đọc được kho và có quyền bấm chạy")

    print("4) Nạp chìa lên Cloudflare…")
    env = dict(os.environ, PATH="/opt/homebrew/bin:" + os.environ.get("PATH", ""))
    p = subprocess.run([WRANGLER, "secret", "put", "GITHUB_TOKEN", "--config",
                        os.path.join(THU_MUC, "wrangler.toml")],
                       input=tok + "\n", text=True, capture_output=True, env=env)
    if p.returncode != 0:
        sys.exit("✘ Nạp lên Cloudflare hỏng:\n" + (p.stderr or p.stdout)[-800:])
    del tok

    print("5) Hỏi lại đồng hồ xem chìa đã sống chưa…")
    for _ in range(6):
        time.sleep(5)
        try:
            with urllib.request.urlopen(WORKER_URL, timeout=20) as r:
                kq = json.load(r)
        except Exception as e:  # noqa: BLE001
            kq = {"loi": str(e)}
        if kq.get("token_ok"):
            print("\n✅ XONG. Từ sáng mai đồng hồ Cloudflare tự bấm quét lúc 03:46 · 04:01 · 04:16 · 04:41,")
            print("   máy Mac tắt vẫn có bản tin. Chìa hết hạn sau 1 năm, khoe.py sẽ báo trước.")
            return
    sys.exit(f"✘ Đã nạp nhưng đồng hồ chưa nhận chìa: {kq.get('loi')}. Chạy lại sau 1 phút.")


if __name__ == "__main__":
    main()
