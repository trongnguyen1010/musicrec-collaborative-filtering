import data from "@/data/error_analysis.json";
import { Card } from "@/components/ui";
import type { ExistingModel } from "@/lib/api";
import { MODEL_NAMES, num, pct } from "@/lib/format";

/**
 * Where the misses come from: test users split into quartiles of how popular the artists in
 * their known history are (scripts/phan_tich_ca_sai.py).
 */
export function ErrorGroups({ model }: { model: ExistingModel }) {
  const rows = data.groups.map((g) => ({ ...g, m: g.models[model] }));
  const first = rows[0].m;
  const last = rows[rows.length - 1].m;
  return (
    <Card className="space-y-4">
      <div>
        <h2 className="text-xl font-semibold">Mô hình hay trượt với ai?</h2>
        <p className="mt-1 text-muted">
          {MODEL_NAMES[model]} trên toàn tập test, chia người dùng thành 4 nhóm bằng nhau theo độ phổ biến của
          các nghệ sĩ họ đã nghe (số người nghe trung bình trên tập huấn luyện).
        </p>
      </div>
      <div className="space-y-3">
        {rows.map((g) => (
          <div key={g.group} className="grid items-center gap-3 sm:grid-cols-[15rem_minmax(0,1fr)_10rem]">
            <div>
              <p className="font-medium">{g.group}</p>
              <p className="text-sm text-muted">
                {g.users} người · {num(g.mainstream_min, 0)}–{num(g.mainstream_max, 0)} người nghe
              </p>
            </div>
            <div className="h-7 overflow-hidden rounded-lg bg-white/5">
              <div
                className="flex h-full items-center rounded-lg bg-blush/70 px-2 text-sm font-semibold text-bg"
                style={{ width: `${g.m.share_zero_hits * 100}%` }}
              >
                {pct(g.m.share_zero_hits)}
              </div>
            </div>
            <p className="text-sm text-muted">
              NDCG@10 <strong className="text-text">{num(g.m.ndcg10, 4)}</strong>
            </p>
          </div>
        ))}
      </div>
      <p className="border-t border-border pt-3">
        Thanh hồng là tỉ lệ người dùng không có gợi ý nào khớp. Với nhóm nghe nhạc ngách nhất, {pct(first.share_zero_hits)}{" "}
        người bị trượt hoàn toàn; với nhóm nghe nhạc phổ biến nhất chỉ {pct(last.share_zero_hits)}. Lọc cộng tác học từ
        hành vi chung, nên sở thích càng riêng thì càng khó đoán.
      </p>
    </Card>
  );
}
