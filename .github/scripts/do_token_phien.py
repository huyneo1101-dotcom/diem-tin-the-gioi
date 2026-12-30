#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Đo mức tiêu thụ token của phiên `claude -p` vừa chạy trên máy GitHub.

VÌ SAO CẦN (đo thật 10/08/2026):
  Phiên quét chạy bằng `CLAUDE_CODE_OAUTH_TOKEN`, tức ăn CÙNG gói Claude của Huy như
  mọi phiên trên máy Mac, nhưng bản ghi phiên nằm trên máy GitHub rồi biến mất cùng
  máy đó. Công cụ `do-token.py` ở nhà chỉ cộng được bản ghi local nên phần này bằng 0
  trong mọi bảng, trong khi job thật chạy 53,6 phút với --max-turns 700.
  Không đo được khoản này thì mọi ngân sách cho routine đêm đều tính thiếu đúng phần
  cạnh tranh trực tiếp với mốc quét tin 04:00.

⛔ CHỈ IN CON SỐ. Repo này CÔNG KHAI, và tệp đính kèm của job công khai thì ai đăng
  nhập cũng tải được. Vì thế:
   - KHÔNG đẩy bản ghi phiên lên làm tệp đính kèm;
   - KHÔNG in nội dung tin nhắn, tên file, đường dẫn hay bất cứ mẩu văn bản nào bóc
     từ bản ghi — chỉ in con số, kèm nhãn việc và tên model lấy từ DANH SÁCH CỐ ĐỊNH
     trong file này (NHAN_VIEC, MODEL, CONG_CU). Không khớp danh sách thì in "khác".
  Bộ test `tests/test-do-token-phien.py` có ca canh đúng điều này.

⚠ KHÔNG ĐƯỢC LÀM GÃY JOB. Bước này chạy sau khi bản tin đã quét xong; nó chỉ đọc.
  Mọi lỗi đều nuốt và trả mã 0 — nhưng phải IN RÕ "KHÔNG ĐO ĐƯỢC" kèm lý do, chứ
  tuyệt đối không in "0 token" như thể đã đo và không có gì.

Dùng:
  python3 .github/scripts/do_token_phien.py
  python3 .github/scripts/do_token_phien.py --goc <thư mục projects>
"""
import json
import os
import re
import sys
import unicodedata
from datetime import datetime

# Cùng bộ trọng số với `~/Claude/HeThong/do-token.py` để hai bên so được với nhau:
# input×1 + cache_write×1,25 + cache_read×0,1 + output×5. Đây là thước so sánh, không
# phải tiền. Cộng token trần thì cache_read (rẻ nhất, đông nhất) sẽ át hết phần còn lại.
TRONG_SO = {'in': 1.0, 'cc': 1.25, 'cr': 0.1, 'out': 5.0}

# ⚠ BẢN GHI CHÉP MỘT LẦN TRẢ LỜI THÀNH NHIỀU DÒNG (mỗi khối nội dung một dòng), dòng nào cũng
# mang nguyên số token của cả lần đó. Tới 27/12/2026 script cộng mọi dòng nên số phồng lên; đo
# trên bản ghi ở máy ngày 16-27/12 là khoảng 2 đến 5 lần, và mức phồng đổi theo từng ngày.
# Nay cộng theo `message.id`, mỗi lần trả lời đúng một lượt. Số KIỂU CŨ vẫn in kèm để so với
# các lượt trước 28/12/2026.

# Vượt mức này (token quy đổi, đếm mỗi lần trả lời một lượt) thì nhắn cho người vận hành.
# Đo 30/12/2026: 03 lượt quét 04:00 ngày 28-30/12 tốn 3,0-3,5 triệu (kiểu cũ 10,6-12,1 triệu).
NGUONG_BAO = 8e6

# Danh sách cố định: chỉ những chữ ở vế trái mới được in ra log công khai.
NHAN_VIEC = [
    ('bổ sung', r'bổ sung|còn hụt|hụt sàn'),
    ('Báo Mới', r'báo mới|\bbm\b'),
    ('think-tank', r'think-?tank'),
    ('sự kiện', r'sự kiện'),
    ('tập trận', r'tập trận'),
    ('tổng kết tuần', r'nhận định tuần|báo cáo tuần'),
    ('khí tài', r'khcn|cnqs|công nghệ|khí tài'),
    ('Úc/Biển Đông/Anh', r'\búc\b|australia|biển đông|địa bàn|\banh\b'),
    ('Mỹ', r'\bmỹ\b'),
]
MODEL = ('opus', 'sonnet', 'haiku', 'fable')
CONG_CU = {'WebSearch': 'tìm', 'WebFetch': 'mở trang', 'Bash': 'lệnh', 'Read': 'đọc tệp'}


def goc_mac_dinh():
    return os.path.join(os.path.expanduser('~'), '.claude', 'projects')


def tim_ban_ghi(goc):
    """Mọi file .jsonl dưới thư mục projects. Trả danh sách đường dẫn."""
    out = []
    for thu_muc, _, files in os.walk(goc):
        for f in files:
            if f.endswith('.jsonl'):
                out.append(os.path.join(thu_muc, f))
    return sorted(out)


def _rong():
    return {'in': 0, 'cc': 0, 'cr': 0, 'out': 0, 'luot': 0}


def _them(c, u):
    c['in'] += u.get('input_tokens', 0) or 0
    c['cc'] += u.get('cache_creation_input_tokens', 0) or 0
    c['cr'] += u.get('cache_read_input_tokens', 0) or 0
    c['out'] += u.get('output_tokens', 0) or 0
    c['luot'] += 1


def _nhan_viec(chu):
    chu = unicodedata.normalize('NFC', chu or '').lower()
    return ' + '.join(n for n, mau in NHAN_VIEC if re.search(mau, chu)) or 'khác'


def doc_phien(p, da_dem):
    """Đọc một file bản ghi. `da_dem` là tập message.id đã cộng, dùng chung cho mọi file."""
    kq = {'that': _rong(), 'cu': _rong(), 'con': 'subagents' in p.split(os.sep), 'model': 'khác',
          'viec': 'khác', 'dinh': 0, 'dau': '', 'cuoi': '', 'dung': {}, 'hong': {}}
    mo_ta = ''
    ten_goi = {}                                # id lần gọi công cụ -> nhãn trong CONG_CU
    da_hong = set()                             # kết quả hỏng cũng chép lặp: mỗi lần gọi đếm một lần
    with open(p, encoding='utf-8', errors='replace') as f:
        for line in f:
            try:
                d = json.loads(line)
            except Exception:
                continue
            m = d.get('message') if isinstance(d, dict) else None
            if not isinstance(m, dict):
                continue
            gio = str(d.get('timestamp') or '')
            if gio:
                kq['dau'] = kq['dau'] or gio
                kq['cuoi'] = gio
            nd = m.get('content')
            if d.get('type') == 'user' and not mo_ta:
                mo_ta = nd if isinstance(nd, str) else ' '.join(
                    str(k.get('text') or '') for k in nd or [] if isinstance(k, dict))
            for k in nd if isinstance(nd, list) else []:
                if not isinstance(k, dict):
                    continue
                if k.get('type') == 'tool_use' and k.get('id') not in ten_goi:
                    ten = CONG_CU.get(k.get('name'), 'khác')
                    ten_goi[k.get('id')] = ten
                    kq['dung'][ten] = kq['dung'].get(ten, 0) + 1
                elif k.get('type') == 'tool_result' and k.get('is_error'):
                    if k.get('tool_use_id') in da_hong:
                        continue
                    da_hong.add(k.get('tool_use_id'))
                    ten = ten_goi.get(k.get('tool_use_id'), 'khác')
                    kq['hong'][ten] = kq['hong'].get(ten, 0) + 1
            u = m.get('usage')
            if not isinstance(u, dict) or not u:
                continue
            _them(kq['cu'], u)
            if m.get('id'):
                if m['id'] in da_dem:
                    continue
                da_dem.add(m['id'])
            _them(kq['that'], u)
            kq['dinh'] = max(kq['dinh'], sum(u.get(x, 0) or 0 for x in (
                'input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')))
            kq['model'] = next((x for x in MODEL if x in str(m.get('model'))), kq['model'])
    if kq['con']:
        try:
            with open(p[:-len('.jsonl')] + '.meta.json', encoding='utf-8') as f:
                viec = _nhan_viec(json.load(f).get('description'))
        except Exception:
            viec = 'khác'
        kq['viec'] = viec if viec != 'khác' else _nhan_viec(mo_ta[:200])
    return kq


def do_het(goc):
    """Trả danh sách phiên có số: phiên chính trước, trợ lý con sau, xếp theo giờ bắt đầu."""
    ds, da_dem = [], set()
    for p in sorted(tim_ban_ghi(goc), key=lambda p: 'subagents' in p.split(os.sep)):
        try:
            kq = doc_phien(p, da_dem)
        except OSError:
            continue
        if kq['cu']['luot']:
            ds.append(kq)
    return sorted(ds, key=lambda k: (k['con'], k['dau']))


def cong(ds, kieu='that'):
    return {k: sum(x[kieu][k] for x in ds) for k in _rong()}


def _so(x):
    return ('%.2f' % (x / 1e6)).replace('.', ',')


def _phut(k):
    try:
        a, b = (datetime.fromisoformat(k[x].replace('Z', '+00:00')) for x in ('dau', 'cuoi'))
        return '%d phút' % round((b - a).total_seconds() / 60)
    except Exception:
        return '? phút'


def bang_phien(ds):
    """Mỗi phiên một dòng, để biết trợ lý nào ngốn. Chỉ số và chữ trong danh sách cố định."""
    out, stt = ['TỪNG PHIÊN (triệu token quy đổi · lượt gọi · ngữ cảnh lớn nhất · thời gian · công cụ)'], 0
    for k in ds:
        if k['con']:
            stt += 1
            ten = 'trợ lý %d [%s]' % (stt, k['viec'])
        else:
            ten = 'phiên chính'
        dung = ', '.join('%s %d%s' % (t, n, ' (hỏng %d)' % k['hong'][t] if k['hong'].get(t) else '')
                         for t, n in sorted(k['dung'].items(), key=lambda x: -x[1]))
        out.append('  %s · %s · %s triệu · %d lượt · %d nghìn · %s · %s'
                   % (ten, k['model'], _so(quy_doi(k['that'])), k['that']['luot'],
                      round(k['dinh'] / 1e3), _phut(k), dung or 'không dùng công cụ'))
    return out


def quy_doi(c):
    return (c['in'] * TRONG_SO['in'] + c['cc'] * TRONG_SO['cc']
            + c['cr'] * TRONG_SO['cr'] + c['out'] * TRONG_SO['out'])


def bao_cao(goc):
    """Trả chuỗi báo cáo. Chỉ số, không một mẩu nội dung nào."""
    if not os.path.isdir(goc):
        return ('KHÔNG ĐO ĐƯỢC — không có thư mục bản ghi phiên (%s).\n'
                'Đây là lời thú nhận, KHÔNG phải "phiên này tiêu 0 token".' % goc)
    dd = tim_ban_ghi(goc)
    if not dd:
        return ('KHÔNG ĐO ĐƯỢC — thư mục bản ghi phiên rỗng (%s).\n'
                'Đây là lời thú nhận, KHÔNG phải "phiên này tiêu 0 token".' % goc)
    ds = do_het(goc)
    c, cu, phien = cong(ds), cong(ds, 'cu'), len(ds)
    if c['luot'] == 0:
        return ('KHÔNG ĐO ĐƯỢC — có %d file bản ghi nhưng không dòng nào mang số liệu '
                'token.\nĐây là lời thú nhận, KHÔNG phải "phiên này tiêu 0 token".'
                % len(dd))
    q = quy_doi(c)
    try:
        tung_phien = bang_phien(ds)
    except Exception as e:                      # hỏng bảng chi tiết thì vẫn còn số tổng
        tung_phien = ['KHÔNG LẬP ĐƯỢC BẢNG TỪNG PHIÊN — %s' % type(e).__name__]
    return '\n'.join([
        'MỨC TIÊU THỤ CỦA PHIÊN QUÉT TRÊN MÁY GITHUB',
        '  quy đổi   : %.1f triệu  (input×1 + cache_write×1,25 + cache_read×0,1 + output×5)' % (q / 1e6),
        '  input     : %d' % c['in'],
        '  cache ghi : %d' % c['cc'],
        '  cache đọc : %d' % c['cr'],
        '  output    : %d' % c['out'],
        '  số lượt   : %d' % c['luot'],
        '  số phiên  : %d' % phien,
        '  kiểu cũ   : %.1f triệu, %d dòng  (đếm trùng, chỉ để so với các lượt trước 28/12/2026)'
        % (quy_doi(cu) / 1e6, cu['luot']),
        *tung_phien,
        'JSON %s' % json.dumps({'quy_doi': round(q), 'in': c['in'], 'cc': c['cc'],
                                'cr': c['cr'], 'out': c['out'], 'luot': c['luot'],
                                'phien': phien, 'quy_doi_cu': round(quy_doi(cu)),
                                'luot_cu': cu['luot']}, ensure_ascii=False),
    ])


def bao_neu_vuot(q):
    """Tốn quá NGUONG_BAO thì nhắn riêng cho người vận hành (đường gửi của canary, DRY_RUN=1 chỉ in)."""
    if q <= NGUONG_BAO:
        return
    trieu = ('%.1f' % (q / 1e6)).replace('.', ',')
    print('::warning title=Lượt quét tốn nhiều bất thường::%s triệu token quy đổi, mức báo %d triệu'
          % (trieu, NGUONG_BAO / 1e6))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import canary
    canary.gui('⚠️ Điểm Tin: lượt quét tin vừa xong tốn nhiều bất thường, hơn gấp đôi mức thường ngày.\n'
               'Phần này trừ vào hạn mức gói Claude, hôm nay có thể hết hạn mức sớm hơn mọi ngày.\n'
               'Bản tin không bị ảnh hưởng. Muốn biết vì sao thì nhắn Claude: '
               '"xem vì sao lượt quét tin tốn nhiều".')


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    goc = goc_mac_dinh()
    if '--goc' in argv:
        goc = argv[argv.index('--goc') + 1]
    try:
        bc = bao_cao(goc)
    except Exception as e:                      # đọc file mà hỏng cũng không được làm gãy job
        bc = 'KHÔNG ĐO ĐƯỢC — %s: %s' % (type(e).__name__, e)
    print(bc)
    # Đưa lên bảng tóm tắt của job cho dễ đọc. Hỏng thì thôi, không kêu.
    tt = os.environ.get('GITHUB_STEP_SUMMARY')
    if tt:
        try:
            with open(tt, 'a', encoding='utf-8') as f:
                f.write('\n```\n' + bc + '\n```\n')
        except OSError:
            pass
    try:
        bao_neu_vuot(quy_doi(cong(do_het(goc))))
    except Exception as e:                      # không nhắn được thì để lại vết, không làm gãy job
        print('::warning::Không gửi được lời báo tốn token: %s' % type(e).__name__)
    return 0                                    # LUÔN 0 — bước đo không được làm gãy bản tin


if __name__ == '__main__':
    sys.exit(main())
