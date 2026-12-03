// ĐỒNG HỒ BÁO THỨC TRÊN CLOUDFLARE cho bản tin sáng Điểm Tin (dựng 03/12/2026).
//
// VÌ SAO: lịch `schedule` của GitHub trễ 1-4 tiếng (đo 27/07/2026), còn hai lớp đúng giờ
// (`scripts/kich_ci.py` + quét local) đều cần máy Mac thức. Lớp này chạy trên máy chủ
// Cloudflare nên Mac tắt vẫn bấm được GitHub chạy quét NGAY qua `workflow_dispatch`.
//
// Lớp này KHÔNG thay lớp nào, chỉ thêm một lưới: mọi mốc đều hỏi trước "đã có ai chạy chưa"
// rồi mới bấm, nên chạy chung với Mac không đẻ lượt thừa. Bấm thừa vẫn an toàn vì khoá
// `state.py claim` trong workflow tự SKIP.
//
// Giờ ở đây là UTC (VN = UTC+7). Đổi giờ thì sửa CẢ `LICH` dưới đây lẫn `crons` trong
// wrangler.toml — hai bên lệch nhau thì mốc nổ mà không khớp việc, `scheduled` ném lỗi.

import { REPO, LICH, ngayVN, quyetDinh } from "./logic.js";

const API = "https://api.github.com";

function hdr(env) {
  if (!env.GITHUB_TOKEN) throw new Error("THIẾU secret GITHUB_TOKEN — đồng hồ không bấm được gì");
  return {
    Authorization: `Bearer ${env.GITHUB_TOKEN}`,
    Accept: "application/vnd.github+json",
    "User-Agent": "diemtin-kich-quet",
    "X-GitHub-Api-Version": "2022-11-28",
  };
}

async function layRuns(env, wf) {
  const r = await fetch(`${API}/repos/${REPO}/actions/workflows/${wf}/runs?per_page=10`, { headers: hdr(env) });
  if (!r.ok) throw new Error(`đọc lượt chạy ${wf} lỗi HTTP ${r.status}`);
  return (await r.json()).workflow_runs || [];
}

async function layState(env) {
  try {
    const r = await fetch(`${API}/repos/${REPO}/contents/logs/state.json?ref=main`, {
      headers: { ...hdr(env), Accept: "application/vnd.github.raw+json" },
    });
    if (!r.ok) return null;
    return JSON.parse(await r.text());
  } catch (e) {
    return null;
  }
}

const ngu = (ms) => new Promise((ok) => setTimeout(ok, ms));

// Bấm rồi XÁC MINH có lượt mới thật (GitHub từng trả 204 mà không tạo lượt), thử 3 lần.
async function bam(env, wf) {
  const inputs = wf === "claude-web-scan.yml" ? { mode: "normal" } : undefined;
  for (let lan = 1; lan <= 3; lan++) {
    const t0 = Date.now() - 5000;
    const r = await fetch(`${API}/repos/${REPO}/actions/workflows/${wf}/dispatches`, {
      method: "POST",
      headers: hdr(env),
      body: JSON.stringify(inputs ? { ref: "main", inputs } : { ref: "main" }),
    });
    if (r.status !== 204) {
      console.log(`lần ${lan}: bấm ${wf} lỗi HTTP ${r.status} ${await r.text()}`);
    } else {
      for (let d = 0; d < 4; d++) {
        await ngu(5000);
        const runs = await layRuns(env, wf);
        if (runs.some((x) => x.event === "workflow_dispatch" && Date.parse(x.created_at) >= t0)) {
          console.log(`✅ đã bấm ${wf}, GitHub đã tạo lượt chạy`);
          return;
        }
      }
      console.log(`lần ${lan}: bấm ${wf} trả 204 nhưng chưa thấy lượt mới`);
    }
    await ngu(15000);
  }
  throw new Error(`BẤM ${wf} HỎNG sau 3 lần — sáng nay có thể không có bản tin`);
}

export default {
  async scheduled(event, env, ctx) {
    const viec = LICH[event.cron];
    if (!viec) throw new Error(`mốc ${event.cron} không có trong LICH — wrangler.toml lệch src/index.js`);
    const now = Date.now();
    const runs = await layRuns(env, viec.wf);
    const state = viec.kieu === "kiem" ? await layState(env) : null;
    const qd = quyetDinh(viec, now, runs, state);
    console.log(`${event.cron} ${viec.kieu} ${viec.wf}: ${qd.bam ? "BẤM" : "bỏ qua"} (${qd.lyDo})`);
    if (!qd.bam) return;
    if (env.DRY_RUN === "1") { console.log("DRY_RUN=1, không bấm thật"); return; }
    await bam(env, viec.wf);
  },

  // Trang xem tình trạng, CHỈ ĐỌC (không bấm được gì): khoe.py gọi để biết chìa khoá còn sống.
  async fetch(req, env) {
    let tokenOk = false, loi = null, hetHan = null;
    try {
      const r = await fetch(`${API}/repos/${REPO}/actions/workflows/claude-web-scan.yml`, { headers: hdr(env) });
      tokenOk = r.ok;
      // GitHub trả hạn của chìa fine-grained trong header này; khoe.py kêu trước khi hết hạn.
      hetHan = r.headers.get("github-authentication-token-expiration");
      if (!r.ok) loi = `HTTP ${r.status}`;
    } catch (e) { loi = String(e.message || e); }
    const state = tokenOk ? await layState(env) : null;
    const ws = (state && state["web-scan"]) || {};
    return Response.json({
      token_ok: tokenOk, loi, token_het_han: hetHan,
      ngay_vn: ngayVN(Date.now()),
      ban_tin_sang_gan_nhat: (ws.lastSuccess || {}).sang || null,
      lich_utc: Object.keys(LICH),
    });
  },
};
