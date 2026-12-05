"use client";

import Link from "next/link";
import { useDeferredValue, useState } from "react";
import { RecommendationList } from "@/components/recommendation-list";
import { ArtistAvatar, Badge, Card, Notice, Pager, Spinner, usePaged } from "@/components/ui";
import { api, type Artist, type RecommendResponse } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { K_OPTIONS } from "../nguoi-dung/profile-selection";

const MAX_ARTISTS = 5;

export function NewUser() {
  const [query, setQuery] = useState("");
  const deferred = useDeferredValue(query.trim());
  const [chosen, setChosen] = useState<Artist[]>([]);
  const [k, setK] = useState(10);
  const ids = chosen.map((artist) => artist.item_id);
  const profileKey = ids.join(",");
  const full = chosen.length === MAX_ARTISTS;
  const search = useApi(`artists:${deferred}`, () => api.artists(deferred, deferred ? 18 : 6));
  const result = useApi(profileKey && `new:${profileKey}:${k}`, () =>
    api.recommend({ history: ids.map((item_id) => ({ item_id })), k }),
  );
  const data = result.data;
  const personalized = data?.model === "m2" && !data.fallback_used;
  const names = new Intl.ListFormat("vi", { type: "conjunction" }).format(chosen.map((artist) => artist.name));
  const resultHeading = data?.fallback_used
    ? "Gợi ý theo độ phổ biến"
    : `Gợi ý dựa trên ${names}`;

  function toggle(artist: Artist) {
    setChosen((current) => {
      if (current.some((item) => item.item_id === artist.item_id)) {
        return current.filter((item) => item.item_id !== artist.item_id);
      }
      return current.length < MAX_ARTISTS ? [...current, artist] : current;
    });
  }

  return (
    <div className="space-y-5 lg:space-y-6">
      <header className="space-y-2">
        <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">Thử với nghệ sĩ bạn thích</h1>
        <p className="text-muted">Chọn 1 đến {MAX_ARTISTS} nghệ sĩ. Danh sách gợi ý cập nhật ngay theo lựa chọn của bạn.</p>
      </header>

      <div className="grid min-w-0 items-start gap-4 lg:grid-cols-[minmax(17rem,1fr)_minmax(0,1.7fr)]">
        <Card className="min-w-0 space-y-4">
          <div>
            <label htmlFor="artist-search" className="font-semibold">Tìm và chọn nghệ sĩ</label>
            <input
              id="artist-search"
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Ví dụ: Coldplay, Lady Gaga, Muse"
              className="mt-2 min-h-11 w-full rounded-xl border border-border bg-bg px-3 py-2 text-sm focus-visible:outline-ice"
              autoComplete="off"
            />
          </div>
          <div className="space-y-2 border-b border-border pb-4">
            <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
              <p className="text-muted">Đã chọn <strong className="text-text">{chosen.length}/{MAX_ARTISTS}</strong></p>
              {chosen.length > 0 && (
                <button onClick={() => setChosen([])} className="font-medium text-lilac hover:underline">Bỏ chọn hết</button>
              )}
            </div>
            {chosen.length > 0 && (
              <ul className="flex flex-wrap gap-2">
                {chosen.map((artist) => (
                  <li key={artist.item_id} className="min-w-0">
                    <button
                      onClick={() => toggle(artist)}
                      aria-label={`Bỏ ${artist.name}`}
                      className="flex max-w-full items-center gap-2 rounded-lg border border-ice/40 bg-ice-soft px-2.5 py-2 text-sm hover:border-ice"
                    >
                      <span className="wrap-anywhere">{artist.name}</span>
                      <span aria-hidden className="shrink-0 text-lilac">×</span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
          <div className="space-y-2">
            <p className="text-sm text-muted">{deferred ? "Kết quả tìm kiếm" : "Nghệ sĩ phổ biến"}</p>
            {search.loading && <Spinner label="Đang tìm nghệ sĩ" />}
            {search.error && <Notice tone="danger">{search.error}</Notice>}
            {search.data?.length === 0 && <p className="text-sm text-muted">Không tìm thấy nghệ sĩ.</p>}
            <div className="flex flex-wrap gap-2">
              {search.data?.map((artist) => {
                const selected = ids.includes(artist.item_id);
                return (
                  <button
                    key={artist.item_id}
                    onClick={() => toggle(artist)}
                    disabled={!selected && full}
                    aria-pressed={selected}
                    className={`flex min-h-10 min-w-0 max-w-full items-center gap-2 rounded-lg border px-2.5 py-1.5 text-left text-sm disabled:opacity-40 ${selected ? "border-ice/50 bg-ice-soft" : "border-border bg-bg hover:border-lilac"}`}
                  >
                    <ArtistAvatar name={artist.name} src={artist.picture_url} size={23} />
                    <span className="min-w-0 wrap-anywhere">{artist.name}</span>
                    <span aria-hidden className="shrink-0 text-lilac">{selected ? "✓" : "+"}</span>
                  </button>
                );
              })}
            </div>
          </div>
        </Card>

        <div className="min-w-0 space-y-4">
          {chosen.length === 0 ? (
            <Card className="space-y-4 border-dashed">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-xl font-semibold">Chưa chọn nghệ sĩ: danh sách phổ biến</h2>
                  <Badge tone="blush">Popularity · dự phòng</Badge>
                </div>
                <p className="text-muted">
                  Khi chưa biết sở thích, hệ thống gợi ý các nghệ sĩ nhiều người nghe nhất. Chọn một nghệ sĩ
                  bên trái để M2 cá nhân hóa danh sách.
                </p>
              </div>
              <PopularityPreview k={k} />
            </Card>
          ) : (
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="min-w-0">
                  <h2 className="text-xl font-bold tracking-tight wrap-anywhere" aria-live="polite">{resultHeading}</h2>
                  {personalized && <p className="mt-1 text-sm text-muted">Danh sách cá nhân hóa bởi M2</p>}
                </div>
                <label className="flex items-center gap-2 text-sm text-muted">
                  Số gợi ý
                  <select
                    value={k}
                    onChange={(event) => setK(Number(event.target.value))}
                    className="min-h-10 rounded-lg border border-border bg-bg px-2 text-text"
                  >
                    {K_OPTIONS.map((value) => <option key={value}>{value}</option>)}
                  </select>
                </label>
              </div>
              {data?.fallback_used && (
                <Notice>
                  {data.fallback_reason === "no_profile_artist_in_m2_catalog"
                    ? "Các nghệ sĩ đã chọn nằm ngoài danh mục M2. Danh sách hiện tại dựa trên độ phổ biến."
                    : "Hệ thống đang dùng danh sách dự phòng theo độ phổ biến."}
                </Notice>
              )}
              {data && data.ignored_item_ids.length > 0 && !data.fallback_used && (
                <Badge tone="neutral">{data.ignored_item_ids.length} nghệ sĩ đã chọn nằm ngoài danh mục M2</Badge>
              )}
              {result.loading && <Spinner label="Đang gợi ý nghệ sĩ" />}
              {result.error && <Notice tone="danger">{result.error}</Notice>}
              {data && <Results data={data} profileKey={profileKey} />}
            </div>
          )}
          <Link href="/ket-qua#m2" className="inline-block text-sm font-semibold text-lilac hover:underline">
            Xem M2 trên tập test <span aria-hidden>→</span>
          </Link>
        </div>
      </div>
    </div>
  );
}

function PopularityPreview({ k }: { k: number }) {
  const result = useApi(`popularity:${k}`, () => api.recommend({ history: [], k }));
  return (
    <div>
      {result.loading && <Spinner label="Đang tải nghệ sĩ phổ biến" />}
      {result.error && <Notice tone="danger">{result.error}</Notice>}
      {result.data && <Results data={result.data} profileKey="popularity" />}
    </div>
  );
}

function Results({ data, profileKey }: { data: RecommendResponse; profileKey: string }) {
  const paged = usePaged(data.recommendations, 5, `${profileKey}:${data.recommendations.length}`);
  if (!data.recommendations.length) return <Notice>Chưa có gợi ý cho lựa chọn này.</Notice>;
  return (
    <Card className="min-w-0">
      <RecommendationList
        items={paged.visible}
        maxListeners={Math.max(...data.recommendations.map((item) => item.listeners))}
      />
      <Pager label="Trang gợi ý" {...paged} />
    </Card>
  );
}
