// Bộ test quyết định "bấm hay không" của đồng hồ Cloudflare.
//   node test.mjs              chạy các ca
//   node test.mjs --tu-kiem    dựng bản hỏng (gỡ từng lớp chặn) và đòi bộ test phải báo đỏ
import { quyetDinh, ngayVN, LICH } from "./src/logic.js";
import { readFileSync } from "node:fs";

const NOW = Date.parse("2026-12-02T21:16:00Z"); // 04:16 VN ngày 03/12
const HOM_NAY = ngayVN(NOW);
const phutTruoc = (p) => new Date(NOW - p * 60000).toISOString();
const KICH = { kieu: "kich", wf: "claude-web-scan.yml" };
const KIEM = { kieu: "kiem", wf: "claude-web-scan.yml" };

export const CA = [
  // [tên, việc, runs, state, kỳ vọng bấm]
  ["kích: chưa ai chạy -> BẤM", KICH, [], null, true],
  ["kích: Mac vừa bấm, đang chạy -> CHẶN", KICH, [{ created_at: phutTruoc(1), status: "in_progress" }], null, false],
  ["kích: đang xếp hàng -> CHẶN", KICH, [{ created_at: phutTruoc(2), status: "queued" }], null, false],
  ["kích: lượt 5' trước lỗi -> BẤM", KICH, [{ created_at: phutTruoc(5), status: "completed", conclusion: "failure" }], null, true],
  ["kích: lượt hôm qua -> BẤM", KICH, [{ created_at: phutTruoc(1440), status: "completed", conclusion: "success" }], null, true],
  ["soát: đã có bản tin hôm nay -> CHẶN", KIEM, [], { "web-scan": { lastSuccess: { sang: HOM_NAY } } }, false],
  ["soát: bản tin hôm qua -> BẤM", KIEM, [], { "web-scan": { lastStatus: "DONE", lastSuccess: { sang: "2026-12-02" } } }, true],
  ["soát: đang chạy nhịp tim tươi -> CHẶN", KIEM, [], { "web-scan": { lastStatus: "RUNNING", heartbeat: phutTruoc(3), lastSuccess: {} } }, false],
  ["soát: RUNNING nhịp tim chết 45' -> BẤM", KIEM, [], { "web-scan": { lastStatus: "RUNNING", heartbeat: phutTruoc(45), lastSuccess: {} } }, true],
  ["soát: lượt đang xếp hàng -> CHẶN", KIEM, [{ created_at: phutTruoc(4), status: "queued" }], { "web-scan": { lastSuccess: {} } }, false],
  ["soát: không đọc được state -> BẤM", KIEM, [], null, true],
];

function chay(fn) {
  let hong = 0;
  for (const [ten, viec, runs, state, kv] of CA) {
    const qd = fn(viec, NOW, runs, state);
    const dat = qd.bam === kv;
    if (!dat) hong++;
    if (!TU_KIEM) console.log(`${dat ? "ĐẠT " : "HỎNG"} ${ten} (${qd.lyDo})`);
  }
  return hong;
}

// Lịch trong wrangler.toml phải trùng khít LICH, lệch là mốc nổ mà không có việc.
function soLich() {
  const toml = readFileSync(new URL("./wrangler.toml", import.meta.url), "utf8");
  const crons = JSON.parse(toml.match(/crons\s*=\s*(\[[^\]]*\])/)[1]);
  const a = [...crons].sort().join("|"), b = Object.keys(LICH).sort().join("|");
  return a === b ? 0 : 1;
}

const TU_KIEM = process.argv.includes("--tu-kiem");
if (!TU_KIEM) {
  const h = chay(quyetDinh) + soLich();
  console.log(h ? `❌ ${h} ca hỏng` : `✅ ${CA.length} ca đạt, lịch khớp`);
  process.exit(h ? 1 : 0);
}

// Tự kiểm: mỗi bản hỏng gỡ một lớp chặn; bộ test PHẢI bắt được từng bản.
const goc = quyetDinh;
const BAN_HONG = {
  "luôn bấm": () => ({ bam: true, lyDo: "hỏng" }),
  "không bao giờ bấm": () => ({ bam: false, lyDo: "hỏng" }),
  "bỏ chặn 'đã có bản tin'": (v, n, r, s) => goc(v, n, r, s && { "web-scan": { ...s["web-scan"], lastSuccess: {} } }),
  "bỏ chặn 'đang chạy'": (v, n, r, s) => goc(v, n, r, s && { "web-scan": { ...s["web-scan"], lastStatus: "DONE" } }),
  "bỏ chặn lượt đang chạy": (v, n, r, s) => goc(v, n, [], s),
};
let lot = 0;
for (const [ten, fn] of Object.entries(BAN_HONG)) {
  const h = chay(fn);
  console.log(`${h ? "BẮT ĐƯỢC" : "LỌT     "} bản hỏng: ${ten} (${h} ca đỏ)`);
  if (!h) lot++;
}
const goc_hong = chay(goc);
console.log(goc_hong ? "❌ bản gốc cũng hỏng" : lot ? `❌ ${lot} bản hỏng lọt` : "✅ tự kiểm đạt: mọi bản hỏng đều bị bắt");
process.exit(goc_hong || lot ? 1 : 0);
