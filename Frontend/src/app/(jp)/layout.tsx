import type { CSSProperties } from 'react';
import Link from 'next/link';
import { BrandMark } from '@/components/layout/Brand';
import { SITE_JA } from '@/config/site';
import { ThemeScript, ThemeToggle } from '@/components/layout/ThemeToggle';
import '../globals.css';

// The storefront's webfonts hold no Japanese. Every device already has a good Japanese face, and using it saves megabytes.
const FONT = { '--font-sans': '"Hiragino Sans", "Hiragino Kaku Gothic ProN", "Noto Sans JP", "Yu Gothic Medium", Meiryo, sans-serif' } as CSSProperties;

export default function JpLayout({ children }: { children: React.ReactNode }) {
  return (
    // suppressHydrationWarning: ThemeScript may set data-theme on <html> before React hydrates.
    <html lang="ja" style={FONT} suppressHydrationWarning>
      <head>
        <ThemeScript />
      </head>
      <body className="font-sans">
        <header className="border-b border-line bg-surface">
          <div className="mx-auto flex max-w-[1080px] items-center justify-between gap-4 px-4 py-3">
            <Link href="/sell" className="flex items-center gap-3 rounded-sm text-ink focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-accent">
              <BrandMark size={34} />
              <span className="text-[15px] font-bold leading-tight">{SITE_JA.legalName}</span>
            </Link>
            <div className="flex items-center gap-2">
              <ThemeToggle labels={{ toDark: 'ダークモードに切り替え', toLight: 'ライトモードに切り替え' }} />
              <Link href="/" lang="en" className="text-sm font-medium text-sub underline-offset-4 hover:text-ink hover:underline">English</Link>
            </div>
          </div>
        </header>
        {children}
        <footer className="border-t border-line bg-surface">
          <dl className="mx-auto grid max-w-[1080px] gap-x-10 gap-y-3 px-4 py-8 text-sm sm:grid-cols-3">
            {SITE_JA.legal.map(([label, value]) => (
              <div key={label}>
                <dt className="text-xs text-sub">{label}</dt>
                <dd className="mt-0.5 text-ink">{value}</dd>
              </div>
            ))}
          </dl>
        </footer>
      </body>
    </html>
  );
}
