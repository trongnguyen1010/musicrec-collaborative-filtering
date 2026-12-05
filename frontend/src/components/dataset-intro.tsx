import { int } from "@/lib/format";
import { results } from "@/lib/results";

/** Step 0 of the demo: the data and what the models are allowed to see. */
export function DatasetIntro() {
  const d = results.dataset;
  const total = d.splits.train + d.splits.validation + d.splits.test;
  const parts = [
    { name: "Huấn luyện", value: d.splits.train, tone: "bg-ice", note: "mô hình học" },
    { name: "Xác thực", value: d.splits.validation, tone: "bg-lilac", note: "chọn cấu hình" },
    { name: "Kiểm thử", value: d.splits.test, tone: "bg-blush", note: "giấu kín, chỉ dùng để chấm" },
  ];
  return (
    <section className="glass grid gap-5 rounded-2xl p-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)]">
      <div className="space-y-2">
        <p className="font-mono text-sm tracking-widest text-ice">BÀI TOÁN</p>
        <p className="text-lg">
          Từ lịch sử nghe của một người, gợi ý <strong>10 nghệ sĩ</strong> họ chưa nghe nhưng sẽ thích.
        </p>
        <p className="text-muted">
          Dữ liệu Last.fm HetRec 2011: <strong className="text-text">{int(d.users)}</strong> người dùng,{" "}
          <strong className="text-text">{int(d.artists)}</strong> nghệ sĩ,{" "}
          <strong className="text-text">{int(d.interactions)}</strong> cặp người dùng – nghệ sĩ kèm lượt nghe.
        </p>
      </div>
      <div className="space-y-3">
        <p className="text-muted">
          Lượt nghe của mỗi người được chia thành ba phần. Mô hình không bao giờ thấy phần kiểm thử; demo dùng
          phần này làm đáp án.
        </p>
        <div className="flex h-4 overflow-hidden rounded-full" aria-hidden>
          {parts.map((p) => (
            <div key={p.name} className={p.tone} style={{ width: `${(p.value / total) * 100}%` }} />
          ))}
        </div>
        <ul className="grid gap-2 sm:grid-cols-3">
          {parts.map((p) => (
            <li key={p.name} className="flex items-start gap-2">
              <span className={`mt-1.5 size-3 shrink-0 rounded-full ${p.tone}`} />
              <span>
                <strong>{p.name}</strong> · {int(p.value)} cặp
                <span className="block text-sm text-muted">{p.note}</span>
              </span>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
