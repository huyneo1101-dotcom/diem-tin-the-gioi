// Phần quyết định "bấm hay không" — hàm thuần, bộ test gọi thẳng.
// Tách khỏi index.js vì Cloudflare coi MỌI export của file chính là điểm vào: xuất hằng số
// ở đó làm Worker hỏng nạp (đo 03/12/2026: 'Incorrect type for map entry').

export const REPO = "huyneo1101-dotcom/diem-tin-the-gioi";

// cron (UTC) -> việc. Khớp mốc Mac ở `kich_ci.py::LICH`, lùi 1 phút để Mac đi trước.
export const LICH = {
  "46 20 * * *": { kieu: "kich", wf: "harvest-ci.yml" },        // 03:46 VN gom ứng viên
  "1 21 * * *": { kieu: "kich", wf: "claude-web-scan.yml" },    // 04:01 VN mốc chính
  "16 21 * * *": { kieu: "kiem", wf: "claude-web-scan.yml" },   // 04:16 VN soát lại
  "41 21 * * *": { kieu: "kiem", wf: "claude-web-scan.yml" },   // 04:41 VN lớp vét
};

const PHUT = 60 * 1000;
export const NHIP_TIM_CHET_PHUT = 30;   // cùng ngưỡng LOCK_STALE_MIN của state.py

export function ngayVN(nowMs) {
  return new Date(nowMs + 7 * 60 * PHUT).toISOString().slice(0, 10);
}

// Có lượt chạy nào "đang lo việc" trong cửa sổ `trongPhut` gần đây không:
// đang xếp hàng / đang chạy, hoặc đã chạy xong thành công.
export function coLuotDangLo(runs, nowMs, trongPhut) {
  return (runs || []).some((r) => {
    const tuoi = (nowMs - Date.parse(r.created_at)) / PHUT;
    if (!(tuoi >= -1 && tuoi <= trongPhut)) return false;
    return r.status !== "completed" || r.conclusion === "success";
  });
}

// Trả về { bam: true|false, lyDo }. Hàm thuần, không gọi mạng: bộ test gọi thẳng.
export function quyetDinh(viec, nowMs, runs, state) {
  if (viec.kieu === "kich") {
    if (coLuotDangLo(runs, nowMs, 20)) return { bam: false, lyDo: "đã có lượt chạy trong 20' qua" };
    return { bam: true, lyDo: "chưa ai bấm" };
  }
  // kieu === "kiem"
  const ws = (state && state["web-scan"]) || null;
  if (ws && (ws.lastSuccess || {}).sang === ngayVN(nowMs)) {
    return { bam: false, lyDo: "đã có bản tin sáng hôm nay" };
  }
  if (ws && ws.lastStatus === "RUNNING") {
    const nhip = Date.parse(ws.heartbeat || ws.lastRunAt);
    // Không đọc được mốc nhịp tim thì coi như còn sống, cùng cách `kich_ci.py::dang_chay`.
    if (isNaN(nhip) || (nowMs - nhip) / PHUT < NHIP_TIM_CHET_PHUT) {
      return { bam: false, lyDo: "phiên quét đang chạy" };
    }
  }
  const dangDo = (runs || []).some((r) =>
    r.status !== "completed" && (nowMs - Date.parse(r.created_at)) / PHUT <= 60);
  if (dangDo) {
    return { bam: false, lyDo: "có lượt đang xếp hàng/đang chạy" };
  }
  // state.json đọc hỏng thì vẫn bấm: thà bấm thừa (khoá claim tự SKIP) còn hơn mất bản tin.
  return { bam: true, lyDo: state ? "chưa có bản tin sáng hôm nay" : "không đọc được state.json" };
}

