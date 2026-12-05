"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/", label: "Gợi ý khớp bao nhiêu?" },
  { href: "/nguoi-dung", label: "M1 thay đổi gì?" },
  { href: "/nguoi-moi", label: "Thử với nghệ sĩ bạn thích" },
  { href: "/ket-qua", label: "Kết quả thực nghiệm" },
] as const;

export function Nav() {
  const pathname = usePathname();
  return (
    <header className="border-b border-border bg-bg/95 md:sticky md:top-0 md:z-30">
      <nav aria-label="Các phần của demo" className="mx-auto flex max-w-[96rem] flex-col gap-x-8 gap-y-3 px-4 py-3 sm:px-6 lg:flex-row lg:items-center lg:px-8">
        <Link href="/" className="flex w-fit items-center gap-2 text-lg font-bold tracking-tight">
          <span aria-hidden="true" className="grid size-8 place-items-center rounded-xl bg-ice text-base text-bg">
            ♪
          </span>
          MusicRec
        </Link>
        <ol className="grid grid-cols-2 gap-1.5 text-sm md:flex md:flex-wrap">
          {LINKS.map((link, index) => {
            const active = pathname === link.href || (pathname === "/luong" && link.href === "/ket-qua");
            return (
              <li key={link.href}>
                <Link
                  href={link.href}
                  aria-current={active ? "page" : undefined}
                  className={`flex h-full items-center gap-2 rounded-xl border px-2.5 py-2 font-medium transition-colors ${
                    active
                      ? "border-ice/40 bg-ice-soft text-text"
                      : "border-transparent text-muted hover:bg-surface-2 hover:text-text"
                  }`}
                >
                  <span aria-hidden="true" className={`grid size-5 shrink-0 place-items-center rounded-full font-mono text-xs ${active ? "bg-ice text-bg" : "bg-surface-2"}`}>
                    {index + 1}
                  </span>
                  {link.label}
                </Link>
              </li>
            );
          })}
        </ol>
      </nav>
    </header>
  );
}
