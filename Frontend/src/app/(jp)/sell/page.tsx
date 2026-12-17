import type { Metadata } from 'next';
import { SITE, SITE_JA, lineHref, telHref } from '@/config/site';
import { termsOf } from '@/lib/names';
import { getTermsServer } from '@/services/reference';
import type { UnitCategory } from '@/types/stock';
import { SellForm, type Suggestions } from './SellForm';

export const metadata: Metadata = {
  title: '車・トラック・重機の高価買取｜M.A.S & SONS 株式会社',
  description: '年式に関係なく高価買取いたします。乗用車、トラック、ダンプ、ユンボ、タイヤショベルなど。査定無料、フォームは24時間受付。茨城県下妻市の古物商です。',
};

const WE_BUY = ['乗用車', 'トラック', 'ダンプ（1t〜10t）', 'ユンボ（油圧ショベル）', 'タイヤショベル', 'ブルドーザー', 'クレーン車', 'トレーラー', 'トラクター', 'その他の建設機械・農業機械'];

const STEPS = [
  ['お問い合わせ', 'フォームに、わかる範囲でご記入ください。写真があると査定がスムーズです。'],
  ['ご連絡・現車確認', '担当者がお電話し、状態を確認します。動かせない機械もご相談ください。'],
  ['金額のご提示', '査定額をお伝えします。金額にご納得いただけない場合は、お断りいただけます。'],
  ['ご契約・お引取り', 'ご本人確認のうえ、ご契約とお引取りの手続きをいたします。'],
];

const CONTACT = 'inline-flex min-h-12 items-center rounded-sm border border-ink px-5 text-[15px] font-bold text-ink hover:bg-surface';

/** Plain text, not a disabled button, and no made-up digits: nobody should try to call it. */
function ComingSoon({ label }: { label: string }) {
  return (
    <p className="inline-flex min-h-12 items-center rounded-sm border border-dashed border-line px-5 text-[15px] text-sub">
      <span className="font-bold">{label}</span><span className="ml-2">準備中</span>
    </p>
  );
}

/** Makes and models in Japanese, to pick from while typing. The form works without them. */
async function getSuggestions(): Promise<Suggestions> {
  const terms = await getTermsServer().catch(() => []);
  const list = (category: UnitCategory) => ({
    make: termsOf(terms, 'make', category).map((t) => t.label_ja ?? t.label_en),
    model: termsOf(terms, 'model', category).map((t) => t.label_ja ?? t.label_en),
  });
  return { vehicle: list('vehicle'), equipment: list('equipment') };
}

export default async function SellPage() {
  const suggestions = await getSuggestions();
  const line = SITE.lineId && lineHref(SITE.lineId, '買取の相談をお願いします。\nメーカー・車種：\n年式：\n走行距離・稼働時間：');
  return (
    <main className="mx-auto grid max-w-[1080px] gap-10 px-4 py-8 sm:py-12 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)] lg:gap-14">
      <div className="flex flex-col gap-9">
        <div>
          <h1 className="text-[28px] font-bold leading-[1.4] text-ink sm:text-[34px]">
            <span className="inline-block">年式に関係なく、</span><span className="inline-block">高価買取いたします。</span>
          </h1>
          <p className="mt-4 text-[15px] leading-[1.9] text-ink">
            車、トラック、建設機械を買い取りしています。古い機械や動かない機械も、まずはご相談ください。査定は無料です。
          </p>
          <a href="#form" className="mt-5 flex min-h-12 items-center justify-center rounded-sm bg-accent px-5 text-base font-bold text-accent-ink hover:opacity-90 lg:hidden">
            無料査定を申し込む
          </a>
          <div className="mt-3 flex flex-wrap gap-3 lg:mt-5">
            {SITE.phone ? (
              <a href={telHref(SITE.phone)} className={CONTACT}>
                電話で相談する <span className="ml-2 tabular-nums">{SITE.phone}</span>
              </a>
            ) : <ComingSoon label="電話" />}
            {line ? (
              // Opens the LINE app on phones. On a computer the link does nothing, so the ID is shown as text too.
              <a href={line} className={CONTACT}>
                LINEで相談する <span className="ml-2 select-all font-normal text-sub">ID: {SITE.lineId}</span>
              </a>
            ) : <ComingSoon label="LINE" />}
          </div>
          {(!SITE.phone || !line) && <p className="mt-3 text-sm leading-[1.8] text-sub">準備中の間は、フォームからご連絡ください。24時間受け付けています。</p>}
        </div>

        <section aria-labelledby="buy-heading">
          <h2 id="buy-heading" className="text-lg font-bold text-ink">買取しているもの</h2>
          <ul className="mt-3 flex flex-wrap gap-2 text-sm text-ink">
            {WE_BUY.map((item) => <li key={item} className="rounded-sm border border-line bg-surface px-3 py-1.5">{item}</li>)}
          </ul>
        </section>

        <section aria-labelledby="steps-heading">
          <h2 id="steps-heading" className="text-lg font-bold text-ink">買取の流れ</h2>
          <ol className="mt-4 flex flex-col gap-5">
            {STEPS.map(([title, text], i) => (
              <li key={title} className="grid grid-cols-[2rem_1fr] gap-x-3">
                <span aria-hidden className="flex h-8 w-8 items-center justify-center rounded-full border border-accent text-sm font-bold text-accent">{i + 1}</span>
                <div>
                  <h3 className="pt-1 font-bold text-ink">{title}</h3>
                  <p className="mt-1 text-sm leading-[1.8] text-sub">{text}</p>
                </div>
              </li>
            ))}
          </ol>
        </section>
      </div>

      <section id="form" aria-labelledby="form-heading" className="scroll-mt-4 self-start rounded-sm border border-line bg-surface p-5 sm:p-7">
        <h2 id="form-heading" className="text-xl font-bold text-ink">無料査定のお申し込み</h2>
        <p className="mt-1 text-sm text-sub">24時間受け付けています。</p>
        <SellForm privacy={SITE_JA.privacy} suggestions={suggestions} />
      </section>
    </main>
  );
}
