"use client";

import Link from "next/link";
import { useState } from "react";
import { ArtistAvatar, Badge, Card, Notice, Segmented, Spinner } from "@/components/ui";
import { api, type Artist, type ExistingModel, type Recommendation, type RecommendResponse } from "@/lib/api";
import { int, MODEL_NAMES, num, pct, signedPct } from "@/lib/format";
import { m1Grid, results, warm } from "@/lib/results";
import { useApi } from "@/lib/use-api";
import { K_OPTIONS, useProfileSelection } from "./profile-selection";
import { RankComparison } from "./rank-comparison";
import { ErrorGroups } from "./error-groups";
import { DatasetIntro } from "@/components/dataset-intro";

const EXAMPLES = [
  { id: "1788", label: "PureSVD khớp đủ" },
  { id: "1002", label: "Cả ba mô hình trượt" },
  { id: "1014", label: "M1 tìm thêm mục khớp" },
];
const MODELS: ExistingModel[] = ["pure_svd", "m1", "implicit_als"];
const LAMBDAS = ["0.5", "0.75", "1.00"] as const;
const BETAS = ["0", "0.10", "0.25", "0.50"] as const;
const PINNED = { lambda: "0.75", beta: "0.50" } as const;

// K=10, seed 42, from outputs/demo/truong_hop_sai_20261205/truong_hop.json.
const ZERO_HITS = { pure_svd: 824, m1: 819, implicit_als: 655 };

const controlClass =
  "min-h-10 rounded-lg border border-border bg-bg px-3 text-sm text-text focus-visible:outline-ice";

function hitCount(items: Recommendation[], targets: Set<string>) {
  return items.filter((item) => targets.has(item.item_id)).length;
}

function ndcg(items: Recommendation[], targets: Set<string>) {
  const ideal = Array.from({ length: Math.min(items.length, targets.size) }, (_, i) => 1 / Math.log2(i + 2));
  const best = ideal.reduce((sum, gain) => sum + gain, 0);
  const gain = items.reduce((sum, item, i) => sum + (targets.has(item.item_id) ? 1 / Math.log2(i + 2) : 0), 0);
  return best ? gain / best : 0;
}

export function ExistingUser({ view }: { view: "audit" | "compare" }) {
  const comparing = view === "compare";
  const { selectedId, selectProfile, k, setK } = useProfileSelection();
  const [draft, setDraft] = useState<string | null>(null);
  const [auditModel, setAuditModel] = useState<ExistingModel>("pure_svd");
  const [lambda, setLambda] = useState<(typeof LAMBDAS)[number]>(PINNED.lambda);
  const [beta, setBeta] = useState<(typeof BETAS)[number]>(PINNED.beta);
  const [applied, setApplied] = useState(true);
  const [detailsOpen, setDetailsOpen] = useState(false);

  const users = useApi("users", api.users);
  const userId = users.data?.find((user) => user.user_id === selectedId)?.user_id ?? users.data?.[0]?.user_id;
  const model = comparing ? "pure_svd" : auditModel;
  const point = applied ? { lambda: Number(lambda), beta: Number(beta) } : { lambda: 1, beta: 0 };
  const ranking = useApi(userId ? `ranking:${userId}:${model}:${k}` : null, () =>
    api.recommend({ user_id: userId!, k: Number(k), model }),
  );
  const reranked = useApi(comparing && userId ? `m1:${userId}:${k}:${point.lambda}:${point.beta}` : null, () =>
    api.recommend({
      user_id: userId!,
      k: Number(k),
      model: "m1",
      m1_lambda: point.lambda,
      m1_beta: point.beta,
    }),
  );
  const targetResponse = useApi(userId ? `targets:${userId}` : null, () => api.testTargets(userId!));
  const history = useApi(detailsOpen && userId ? `history:${userId}` : null, () => api.history(userId!, 20));
  const targets = targetResponse.data?.items;
  const targetIds = targets && new Set(targets.map((artist) => artist.item_id));
  const error = users.error ?? ranking.error ?? reranked.error ?? targetResponse.error;
  const busy = users.loading || ranking.loading || reranked.loading || targetResponse.loading;
  const invalidId = draft && users.data && !users.data.some((user) => user.user_id === draft);

  function pick(id: string) {
    selectProfile(id);
    setDraft(null);
  }

  function pickRandom() {
    const others = users.data?.filter((user) => user.user_id !== userId);
    if (others?.length) pick(others[Math.floor(Math.random() * others.length)].user_id);
  }

  return (
    <div className="space-y-5 lg:space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-2">
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
            {comparing ? "M1 thay đổi gì?" : "Gợi ý khớp bao nhiêu?"}
          </h1>
          <p className="max-w-3xl text-muted">
            {comparing
              ? "So sánh cùng một hồ sơ trước và sau khi M1 tái xếp hạng nghệ sĩ."
              : "Đối chiếu gợi ý với những nghệ sĩ người dùng đã nghe trong phần dữ liệu dành để kiểm thử."}
          </p>
        </div>
        <Link
          href={comparing ? "/nguoi-moi" : "/nguoi-dung"}
          className="hidden shrink-0 rounded-xl bg-ice px-4 py-2 text-sm font-semibold text-bg hover:bg-lilac sm:inline-block"
        >
          {comparing ? "Thử với nghệ sĩ bạn thích" : "Xem M1 thay đổi gì"} <span aria-hidden>→</span>
        </Link>
      </header>

      {!comparing && <DatasetIntro />}

      <Card className="flex flex-wrap items-end gap-x-6 gap-y-3 max-sm:gap-x-3 max-sm:p-4">
        <div className="space-y-1.5">
          <label htmlFor="demo-profile" className="block text-sm font-medium">Mã hồ sơ</label>
          <div className="flex gap-2">
            <input
              id="demo-profile"
              list="demo-profiles"
              value={draft ?? userId ?? selectedId}
              onChange={(event) => {
                const id = event.target.value.trim();
                if (users.data?.some((user) => user.user_id === id)) pick(id);
                else setDraft(id);
              }}
              disabled={!users.data?.length}
              aria-invalid={Boolean(invalidId)}
              aria-describedby={invalidId ? "invalid-demo-profile" : undefined}
              inputMode="numeric"
              className={controlClass + " w-24 font-mono max-sm:w-18"}
            />
            <datalist id="demo-profiles">
              {users.data?.map((user) => <option key={user.user_id} value={user.user_id} />)}
            </datalist>
            <button
              type="button"
              disabled={!users.data || users.data.length < 2}
              onClick={pickRandom}
              className={controlClass + " hidden text-muted hover:border-ice disabled:opacity-50 sm:inline-block"}
            >
              Ngẫu nhiên
            </button>
          </div>
        </div>
        {!comparing && (
          <div className="space-y-1.5">
            <label htmlFor="audit-model" className="block text-sm font-medium">Mô hình</label>
            <select
              id="audit-model"
              value={auditModel}
              onChange={(event) => setAuditModel(event.target.value as ExistingModel)}
              className={controlClass}
            >
              {MODELS.map((value) => <option value={value} key={value}>{MODEL_NAMES[value]}</option>)}
            </select>
          </div>
        )}
        <div className="min-w-0 space-y-1.5">
          <p className="hidden text-sm font-medium sm:block">Hồ sơ mẫu</p>
          <label className="block space-y-1.5 sm:hidden">
            <span className="block text-sm font-medium">Hồ sơ mẫu</span>
            <select
              value={EXAMPLES.some(({ id }) => id === userId) ? userId : ""}
              onChange={(event) => pick(event.target.value)}
              disabled={!users.data?.length}
              className={controlClass + " max-w-full"}
            >
              <option value="" disabled>Chọn hồ sơ mẫu</option>
              {EXAMPLES.map(({ id, label }) => (
                <option key={id} value={id} disabled={!users.data?.some((user) => user.user_id === id)}>
                  {label} · {id}
                </option>
              ))}
            </select>
          </label>
          <div className="hidden flex-wrap gap-2 sm:flex">
            {EXAMPLES.map(({ id, label }) => (
              <button
                type="button"
                key={id}
                onClick={() => pick(id)}
                aria-pressed={userId === id}
                disabled={!users.data?.some((user) => user.user_id === id)}
                className={`min-h-10 rounded-lg border px-3 text-left text-sm disabled:opacity-45 ${userId === id ? "border-ice/60 bg-ice-soft" : "border-border bg-bg hover:border-ice"}`}
              >
                {label} <span className="font-mono text-xs text-muted">· {id}</span>
              </button>
            ))}
          </div>
        </div>
        {invalidId && <p id="invalid-demo-profile" className="w-full text-sm text-danger">Không tìm thấy hồ sơ {draft}. Đang hiển thị hồ sơ {userId}.</p>}
      </Card>

      {error && <Notice tone="danger">{error}</Notice>}
      {busy && <Spinner label="Đang tải gợi ý và dữ liệu đối chiếu" />}
      {users.data?.length === 0 && <Notice>Không có hồ sơ để đối chiếu.</Notice>}

      {ranking.data && (
        comparing
          ? reranked.data && (
            <div className="grid min-w-0 items-start gap-4 xl:grid-cols-[minmax(0,1fr)_22rem]">
              <ComparisonSummary
                userId={userId!}
                base={ranking.data}
                m1={reranked.data}
                targets={targetIds}
                applied={applied}
              />
              <div className="min-w-0 xl:col-start-1 xl:row-start-1">
                <RankComparison base={ranking.data} m1={reranked.data} applied={applied} hits={targetIds} />
              </div>
            </div>
          )
          : (
            <div className="grid min-w-0 items-start gap-4 xl:grid-cols-[minmax(0,1fr)_22rem]">
              <AuditSummary model={model} userId={userId!} k={Number(k)} items={ranking.data.recommendations} targets={targetIds} />
              <div className="grid min-w-0 items-start gap-4 md:grid-cols-2 xl:col-start-1 xl:row-start-1">
                <AuditLists items={ranking.data.recommendations} targets={targets} />
              </div>
            </div>
          )
      )}

      {!comparing && <ErrorGroups model={model} />}

      <details className="glass rounded-2xl px-5 py-4" onToggle={(event) => setDetailsOpen(event.currentTarget.open)}>
        <summary className="cursor-pointer font-semibold">Chi tiết</summary>
        <div className="mt-4 space-y-5">
          <div className="flex flex-wrap items-start gap-4">
            <button
              type="button"
              disabled={!users.data || users.data.length < 2}
              onClick={pickRandom}
              className={controlClass + " text-muted hover:border-ice disabled:opacity-50 sm:hidden"}
            >
              Hồ sơ ngẫu nhiên
            </button>
            <div className="space-y-1.5">
              <p className="text-sm font-medium">Số gợi ý K</p>
              <Segmented label="Số gợi ý K" value={k} onChange={setK} options={K_OPTIONS.map((value) => ({ value, label: value }))} />
            </div>
            {comparing && (
              <>
                <label className="flex min-h-10 items-center gap-2 text-sm">
                  <input type="checkbox" checked={applied} onChange={(event) => setApplied(event.target.checked)} className="size-4 accent-ice" />
                  Bật tái xếp hạng M1
                </label>
                <fieldset disabled={!applied} className="flex min-w-0 flex-wrap gap-4 disabled:opacity-50">
                  <div className="space-y-1.5">
                    <p className="text-sm font-medium">λ · độ liên quan</p>
                    <Segmented label="Lambda" value={lambda} onChange={setLambda} options={LAMBDAS.map((value) => ({ value, label: num(Number(value), 2) }))} />
                  </div>
                  <div className="space-y-1.5">
                    <p className="text-sm font-medium">β · phạt phổ biến</p>
                    <Segmented label="Beta" value={beta} onChange={setBeta} options={BETAS.map((value) => ({ value, label: num(Number(value), 2) }))} />
                  </div>
                </fieldset>
              </>
            )}
          </div>
          {comparing && <ValidationNote point={point} />}
          <div>
            <h2 className="text-sm font-semibold">Lịch sử đã biết trước khi gợi ý</h2>
            {history.loading && <Spinner />}
            {history.error && <Notice tone="danger">{history.error}</Notice>}
            {history.data && (
              <>
                <p className="my-2 text-sm text-muted">{int(history.data.total)} nghệ sĩ. Hiển thị các nghệ sĩ được nghe nhiều nhất.</p>
                <ul className="flex flex-wrap gap-2">
                  {history.data.items.map((item) => (
                    <li key={item.item_id} className="flex items-center gap-2 rounded-lg bg-bg px-2 py-1 text-sm">
                      <ArtistAvatar name={item.name} src={item.picture_url} size={24} />
                      {item.name}
                    </li>
                  ))}
                </ul>
              </>
            )}
          </div>
        </div>
      </details>
    </div>
  );
}

function AuditSummary({ model, userId, k, items, targets }: {
  model: ExistingModel;
  userId: string;
  k: number;
  items: Recommendation[];
  targets?: Set<string>;
}) {
  const hit = targets && hitCount(items, targets);
  const benchmark = k === 10 ? warm(model) : null;
  const evaluatedUsers = results.dataset.test_users_with_targets;
  return (
    <aside className="space-y-4 xl:col-start-2 xl:row-start-1">
      <Card className="space-y-3 border-ice/30">
        <h2 className="text-base font-medium text-muted">Hồ sơ {userId} · {MODEL_NAMES[model]}</h2>
        {targets?.size && hit !== undefined ? (
          <>
            <p className="text-6xl font-bold tracking-tight tabular-nums text-ice">{hit}<span className="text-2xl text-muted"> / {items.length}</span></p>
            <p className="text-base">
              Gợi ý khớp. Tìm được <strong>{hit}/{targets.size}</strong> nghệ sĩ trong tập test.
            </p>
            <p className="border-t border-border pt-3 text-base text-muted">Điểm xếp hạng (NDCG@{k}) <strong className="ml-1 text-text">{num(ndcg(items, targets), 4)}</strong></p>
          </>
        ) : (
          <p className="text-base text-muted">{targets ? "Hồ sơ này không có nghệ sĩ hợp lệ trong tập test." : "Chưa có dữ liệu đối chiếu."}</p>
        )}
      </Card>
      {benchmark && (
        <Card className="space-y-2">
          <h2 className="text-base font-semibold">Toàn tập test · Top 10</h2>
          <p className="text-sm text-muted">{MODEL_NAMES[model]} · seed 42</p>
          <p className="text-base text-muted">NDCG@10 trung bình <strong className="text-text">{num(benchmark.ndcg, 4)}</strong></p>
          <p className="text-base text-muted"><strong className="text-text">{int(ZERO_HITS[model])}/{int(evaluatedUsers)} ({pct(ZERO_HITS[model] / evaluatedUsers)})</strong> hồ sơ có 0 gợi ý khớp.</p>
        </Card>
      )}
    </aside>
  );
}

function AuditLists({ items, targets }: { items: Recommendation[]; targets?: Artist[] }) {
  const targetIds = new Set(targets?.map((artist) => artist.item_id));
  const recommended = new Set(items.map((item) => item.item_id));
  return (
    <>
      <Card className="min-w-0 space-y-3">
        <h2 className="font-semibold">Top {items.length} mô hình gợi ý</h2>
        <ol className="space-y-1.5">
          {items.map((item) => (
            <li key={item.item_id} className={`flex min-h-11 items-center gap-2 rounded-lg px-2 py-1.5 ${targetIds.has(item.item_id) ? "bg-mint-soft" : "bg-bg/55"}`}>
              <span className="w-5 shrink-0 text-center font-mono text-sm text-muted">{item.rank}</span>
              <ArtistAvatar name={item.name} src={item.picture_url} size={30} />
              <a href={item.url || undefined} target="_blank" rel="noreferrer" className="min-w-0 flex-1 wrap-anywhere text-base hover:underline">{item.name}</a>
              {targetIds.has(item.item_id) && <Badge tone="mint">Khớp test</Badge>}
            </li>
          ))}
        </ol>
      </Card>
      <Card className="min-w-0 space-y-3">
        <div>
          <h2 className="font-semibold">Nghệ sĩ đã nghe trong tập test</h2>
          <p className="mt-1 text-base text-muted">Phần dữ liệu được giữ lại để đối chiếu gợi ý.</p>
        </div>
        {targets?.length ? (
          <ul className="space-y-1.5">
            {targets.map((artist) => {
              const matched = recommended.has(artist.item_id);
              return (
                <li key={artist.item_id} className={`flex min-h-11 items-center gap-2 rounded-lg px-2 py-1.5 ${matched ? "bg-mint-soft" : "bg-bg/55"}`}>
                  <ArtistAvatar name={artist.name} src={artist.picture_url} size={30} />
                  <span className="min-w-0 flex-1 wrap-anywhere text-base">{artist.name}</span>
                  <Badge tone={matched ? "mint" : "blush"}>{matched ? "Khớp test" : "Bỏ sót"}</Badge>
                </li>
              );
            })}
          </ul>
        ) : (
          <p className="text-base text-muted">{targets ? "Không có nghệ sĩ hợp lệ trong tập test." : "Chưa có dữ liệu đối chiếu."}</p>
        )}
      </Card>
    </>
  );
}

function ComparisonSummary({ userId, base, m1, targets, applied }: {
  userId: string;
  base: RecommendResponse;
  m1: RecommendResponse;
  targets?: Set<string>;
  applied: boolean;
}) {
  const baseMean = base.mean_listeners;
  const m1Mean = m1.mean_listeners;
  return (
    <aside className="xl:col-start-2 xl:row-start-1">
      <Card className="space-y-3 border-ice/30">
        <div>
          <h2 className="font-semibold">Hồ sơ {userId}</h2>
          <p className="mt-1 text-base text-muted">Số người nghe trung bình của nghệ sĩ được gợi ý</p>
        </div>
        {baseMean !== null && m1Mean !== null && (
          <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
            <p className="text-3xl font-bold tracking-tight tabular-nums">
              <span className="text-ice">{num(baseMean, 1)}</span> <span className="text-muted">→</span> <span className="text-mint">{num(m1Mean, 1)}</span>
            </p>
            {baseMean > 0 && <Badge tone={m1Mean < baseMean ? "mint" : "neutral"}>{signedPct(baseMean, m1Mean)}</Badge>}
          </div>
        )}
        {targets && (
          <div className="space-y-1 border-t border-border pt-3 text-base">
            <p className="text-muted">Gợi ý khớp tập test</p>
            {targets.size > 0 ? (
              <>
                <p className="flex flex-wrap justify-between gap-x-2"><span>PureSVD</span><strong>{hitCount(base.recommendations, targets)}/{base.recommendations.length}</strong></p>
                <p className="flex flex-wrap justify-between gap-x-2"><span>{applied ? "PureSVD + M1" : "M1 tắt"}</span><strong>{hitCount(m1.recommendations, targets)}/{m1.recommendations.length}</strong></p>
              </>
            ) : <p className="text-muted">Hồ sơ này không có nghệ sĩ hợp lệ trong tập test.</p>}
          </div>
        )}
        <Link href="/ket-qua#m1" className="inline-block text-base font-semibold text-lilac hover:underline">
          Xem kết quả M1 trên toàn tập test <span aria-hidden>→</span>
        </Link>
      </Card>
    </aside>
  );
}

function ValidationNote({ point }: { point: { lambda: number; beta: number } }) {
  const result = m1Grid(point.lambda, point.beta);
  const baseline = m1Grid(1, 0);
  return (
    <p className="text-sm text-muted">
      <strong className="text-text">Toàn tập validation · Top 10</strong>
      {" · "}NDCG@10 {num(result.ndcg, 4)} ({signedPct(baseline.ndcg, result.ndcg)})
      {" · "}ARP {num(result.arp, 1)} ({signedPct(baseline.arp, result.arp)})
    </p>
  );
}
