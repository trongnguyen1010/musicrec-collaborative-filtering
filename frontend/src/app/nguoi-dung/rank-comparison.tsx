"use client";

import { AnimatePresence, motion } from "motion/react";
import { ListenerBar, listenerShare } from "@/components/recommendation-list";
import { ArtistAvatar, Badge, Card } from "@/components/ui";
import type { Recommendation, RecommendResponse } from "@/lib/api";
import { int } from "@/lib/format";

const ROW = 60;

export function RankComparison({
  base,
  m1,
  applied,
  hits,
}: {
  base: RecommendResponse;
  m1: RecommendResponse;
  applied: boolean;
  hits?: Set<string>;
}) {
  const baseRank = new Map(base.recommendations.map((r) => [r.item_id, r.rank]));
  const m1Rank = new Map(m1.recommendations.map((r) => [r.item_id, r.rank]));
  const dropped = base.recommendations.filter((r) => !m1Rank.has(r.item_id));
  const max = Math.max(...[...base.recommendations, ...m1.recommendations].map((r) => r.listeners));
  const n = base.recommendations.length;
  return (
      <Card className="space-y-4">
        <div>
          <h2 className="font-semibold">Hai danh sách Top {n}</h2>
          <p className="mt-1 text-sm text-muted">Thanh ngang thể hiện số người nghe trên tập huấn luyện.</p>
        </div>
        <div className="grid gap-y-4 md:grid-cols-[minmax(0,1fr)_3.5rem_minmax(0,1fr)] md:gap-x-2 md:gap-y-2">
          <section className="min-w-0 md:contents">
            <h3 className="mb-2 rounded-lg bg-ice-soft px-3 py-2 font-semibold text-lilac md:col-start-1 md:row-start-1 md:mb-0">PureSVD</h3>
            <div className="min-w-0 md:col-start-1 md:row-start-2">
              <Column items={base.recommendations} max={max} hits={hits} />
            </div>
          </section>
          <div className="hidden md:col-start-2 md:row-start-2 md:block">
            <Connectors base={base.recommendations} m1Rank={m1Rank} n={n} />
          </div>
          <section className="min-w-0 md:contents">
            <h3 className="mb-2 rounded-lg bg-mint-soft px-3 py-2 font-semibold text-mint md:col-start-3 md:row-start-1 md:mb-0">{applied ? "PureSVD + M1" : "M1 tắt"}</h3>
            <div className="min-w-0 md:col-start-3 md:row-start-2">
              <Column items={m1.recommendations} max={max} baseRank={baseRank} hits={hits} />
            </div>
          </section>
        </div>
        {dropped.length > 0 && (
          <div className="flex flex-wrap items-center gap-2 border-t border-border pt-4 text-sm">
            <span className="text-muted">Rời khỏi top {n} khi bật M1:</span>
            {dropped.map((r) => (
              <span key={r.item_id} className="rounded-full bg-blush-soft px-2.5 py-0.5 text-blush">
                {r.name} · {int(r.listeners)} người nghe
              </span>
            ))}
          </div>
        )}
        <details className="border-t border-border pt-3">
          <summary className="cursor-pointer text-sm text-muted">Cách đọc đổi hạng</summary>
          <div className="mt-2"><Legend showHits={hits !== undefined} /></div>
        </details>
      </Card>
  );
}

function Legend({ showHits }: { showHits: boolean }) {
  return (
    <div className="flex flex-wrap gap-x-5 gap-y-2 text-sm text-muted">
      <span className="flex items-center gap-2">
        <span className="h-0.5 w-6 rounded bg-mint" /> lên hạng
      </span>
      <span className="flex items-center gap-2">
        <span className="h-0.5 w-6 rounded bg-blush" /> xuống hạng
      </span>
      <span className="flex items-center gap-2">
        <span className="w-6 border-t-2 border-dashed border-blush" /> rời khỏi danh sách
      </span>
      <span className="flex items-center gap-2">
        <Badge tone="mint">mới</Badge> M1 đưa vào
      </span>
      {showHits && (
        <span className="flex items-center gap-2">
          <Badge tone="mint">Khớp test</Badge> có trong tập test
        </span>
      )}
    </div>
  );
}

function Column({
  items,
  max,
  baseRank,
  hits,
}: {
  items: Recommendation[];
  max: number;
  baseRank?: Map<string, number>;
  hits?: Set<string>;
}) {
  return (
    <ol className="relative" style={{ height: items.length * ROW }}>
      <AnimatePresence initial={false}>
        {items.map((item) => {
          const before = baseRank?.get(item.item_id);
          const delta = baseRank ? (before === undefined ? null : before - item.rank) : undefined;
          return (
            <motion.li
              key={item.item_id}
              initial={{ opacity: 0, x: 16 }}
              animate={{ opacity: 1, x: 0, top: (item.rank - 1) * ROW }}
              exit={{ opacity: 0, x: 16 }}
              transition={{ type: "spring", stiffness: 260, damping: 28 }}
              className={`absolute inset-x-0 flex items-center gap-2 rounded-lg px-2 ${hits?.has(item.item_id) ? "bg-mint-soft" : "bg-bg/45"}`}
              style={{ height: ROW }}
            >
              <span className="w-5 text-right font-mono text-sm tabular-nums text-muted">
                {item.rank}
              </span>
              <div className="hidden sm:block"><ArtistAvatar name={item.name} src={item.picture_url} size={28} /></div>
              <div className="min-w-0 flex-1 space-y-1.5">
                <div className="flex items-center gap-2">
                  <span className="min-w-0 flex-1 truncate text-sm font-medium" title={item.name}>{item.name}</span>
                  {delta !== undefined && <Delta delta={delta} />}
                  {hits?.has(item.item_id) && <span className="shrink-0 text-xs font-semibold text-mint">Khớp test</span>}
                </div>
                <div className="flex items-center gap-2">
                  <ListenerBar share={listenerShare(item.listeners, max)} />
                  <span className="w-12 shrink-0 text-right font-mono text-sm tabular-nums text-muted">
                    {int(item.listeners)}
                  </span>
                </div>
              </div>
            </motion.li>
          );
        })}
      </AnimatePresence>
    </ol>
  );
}

function Delta({ delta }: { delta: number | null }) {
  if (delta === null) return <Badge tone="mint">mới</Badge>;
  if (delta === 0) return null;
  return delta > 0 ? (
    <span className="shrink-0 rounded-full bg-mint-soft px-2 font-mono text-sm text-mint">▲ {delta}</span>
  ) : (
    <span className="shrink-0 rounded-full bg-blush-soft px-2 font-mono text-sm text-blush">
      ▼ {-delta}
    </span>
  );
}

/** Lines from each PureSVD rank to the same artist's M1 rank; dashed if it left the list. */
function Connectors({
  base,
  m1Rank,
  n,
}: {
  base: Recommendation[];
  m1Rank: Map<string, number>;
  n: number;
}) {
  const height = n * ROW;
  const y = (rank: number) => (rank - 0.5) * ROW;
  return (
    <svg width="100%" height={height} viewBox={`0 0 80 ${height}`} preserveAspectRatio="none" aria-hidden>
      {base.map((item) => {
        const to = m1Rank.get(item.item_id);
        const from = y(item.rank);
        const end = to === undefined ? height - 4 : y(to);
        const color =
          to === undefined || to > item.rank
            ? "#f472b6"
            : to < item.rank
              ? "#4ade80"
              : "rgba(255,255,255,0.22)";
        return (
          <path
            key={item.item_id}
            d={`M0 ${from} C40 ${from}, 40 ${end}, ${to === undefined ? 60 : 80} ${end}`}
            fill="none"
            stroke={color}
            strokeWidth={2}
            strokeLinecap="round"
            strokeDasharray={to === undefined ? "4 4" : undefined}
          />
        );
      })}
    </svg>
  );
}
