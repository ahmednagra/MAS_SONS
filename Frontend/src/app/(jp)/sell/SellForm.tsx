'use client';
import Image from 'next/image';
import { useEffect, useRef, useState, useTransition, type ComponentProps, type FormEvent, type ReactNode } from 'react';
import { shrinkImage } from '@/lib/shrink-image';
import { submitBuybackLead } from './actions';
import { MAX_PHOTOS } from './limits';

const CONTROL = 'w-full rounded-sm border border-line bg-paper px-3 py-3 text-base text-ink placeholder:text-sub focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent';

function Field({ label, required = false, children }: { label: string; required?: boolean; children: ReactNode }) {
  return (
    <label className="flex flex-col gap-1.5">
      <span className="text-sm font-bold text-ink">
        {label}
        {required ? <span className="ml-2 text-xs text-accent">必須</span> : <span className="ml-2 text-xs font-normal text-sub">任意</span>}
      </span>
      {children}
    </label>
  );
}

function Text({ label, ...props }: ComponentProps<'input'> & { label: string; name: string }) {
  return <Field label={label} required={props.required}><input {...props} className={CONTROL} /></Field>;
}

export type Suggestions = Record<'vehicle' | 'equipment', { make: string[]; model: string[] }>;

interface Photo { id: string; blob: Blob; url: string }

export function SellForm({ privacy, suggestions }: { privacy: string; suggestions: Suggestions }) {
  const [category, setCategory] = useState<'vehicle' | 'equipment'>('vehicle');
  const [photos, setPhotos] = useState<Photo[]>([]);
  const [photoNote, setPhotoNote] = useState<string>();
  const [reading, setReading] = useState(false);
  const [error, setError] = useState<string>();
  const [reference, setReference] = useState<number>();
  const [pending, startTransition] = useTransition();
  const submissionId = useRef<string>(undefined);
  const photosRef = useRef<Photo[]>([]);
  const doneRef = useRef<HTMLDivElement>(null);
  const vehicle = category === 'vehicle';

  useEffect(() => { photosRef.current = photos; }, [photos]);
  useEffect(() => () => photosRef.current.forEach((p) => URL.revokeObjectURL(p.url)), []);
  useEffect(() => { if (reference) doneRef.current?.focus(); }, [reference]);

  async function addPhotos(files: File[]) {
    setPhotoNote(undefined);
    setReading(true);
    const room = MAX_PHOTOS - photos.length;
    const added: Photo[] = [];
    let unreadable = 0;
    // One at a time: decoding several large photos at once can crash the tab on an older phone.
    for (const file of files.slice(0, room)) {
      try {
        const blob = await shrinkImage(file);
        added.push({ id: crypto.randomUUID(), blob, url: URL.createObjectURL(blob) });
      } catch {
        unreadable += 1;
      }
    }
    setPhotos((current) => [...current, ...added]);
    setReading(false);
    const notes = [
      files.length > room && `写真は${MAX_PHOTOS}枚までです。`,
      unreadable > 0 && `${unreadable}枚の写真を読み込めませんでした。別の写真をお試しください。`,
    ].filter(Boolean);
    setPhotoNote(notes.join('') || undefined);
  }

  function removePhoto(photo: Photo) {
    URL.revokeObjectURL(photo.url);
    setPhotos((current) => current.filter((p) => p.id !== photo.id));
    setPhotoNote(undefined);
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    // Kept across retries: if the first try was saved but the answer got lost, sending again doesn't save it twice.
    submissionId.current ??= crypto.randomUUID();
    data.set('submission_id', submissionId.current);
    photos.forEach((p, i) => data.append('photos', p.blob, `photo-${i + 1}.jpg`));
    startTransition(async () => {
      setError(undefined);
      try {
        const result = await submitBuybackLead(data);
        if (result.reference) setReference(result.reference);
        else setError(result.error);
      } catch {
        setError('送信できませんでした。通信状況をご確認のうえ、もう一度お試しください。入力内容は残っています。');
      }
    });
  }

  if (reference) {
    return (
      <div ref={doneRef} tabIndex={-1} className="mt-6 outline-none">
        <h3 className="text-lg font-bold text-ink">お申し込みを受け付けました</h3>
        <p className="mt-3 text-[15px] leading-[1.9] text-ink">ありがとうございます。担当者よりお電話でご連絡いたします。</p>
        <p className="mt-4 border-t border-line pt-4 text-sm text-sub">受付番号 <strong className="ml-2 text-lg tabular-nums text-ink">{reference}</strong></p>
      </div>
    );
  }

  return (
    <form onSubmit={onSubmit} className="mt-6 flex flex-col gap-5">
      <fieldset>
        <legend className="mb-1.5 text-sm font-bold text-ink">売りたいもの</legend>
        <div className="grid grid-cols-2 gap-2">
          {([['vehicle', '車・トラック'], ['equipment', '重機・農機']] as const).map(([value, label]) => (
            <label key={value} className="flex min-h-12 cursor-pointer items-center justify-center gap-2 rounded-sm border border-line text-[15px] font-bold text-ink has-checked:border-accent has-checked:bg-paper has-focus-visible:outline has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-accent">
              <input type="radio" name="category" value={value} checked={category === value} onChange={() => setCategory(value)} className="accent-accent outline-none" />
              {label}
            </label>
          ))}
        </div>
      </fieldset>

      <datalist id="makes">{suggestions[category].make.map((name) => <option key={name} value={name} />)}</datalist>
      <datalist id="models">{suggestions[category].model.map((name) => <option key={name} value={name} />)}</datalist>
      <div className="grid gap-5 sm:grid-cols-2">
        <Text label="メーカー" name="make" list="makes" required maxLength={100} placeholder={vehicle ? '例：トヨタ' : '例：コマツ'} />
        <Text label={vehicle ? '車種' : '機種・型式'} name="model" list="models" required maxLength={200} placeholder={vehicle ? '例：ハイエース' : '例：PC200-8'} />
        <Text label="年式（西暦）" name="year" inputMode="numeric" maxLength={10} placeholder="例：2012" />
        <Text label={vehicle ? '走行距離（km）' : '稼働時間（h）'} name="usage" inputMode="numeric" maxLength={15} placeholder={vehicle ? '例：85,000' : '例：6,200'} />
        <Field label="動かせますか">
          <select name="is_movable" defaultValue="" className={CONTROL}>
            <option value="">わからない</option>
            <option value="true">動かせる</option>
            <option value="false">動かせない</option>
          </select>
        </Field>
        <Text label="保管場所" name="location" maxLength={200} placeholder="例：茨城県つくば市" />
      </div>

      <Field label="状態・ご希望など">
        <textarea name="message" rows={3} maxLength={2000} placeholder="故障や傷、ご希望の金額、複数台ある場合の台数など" className={CONTROL} />
      </Field>

      <div>
        <p id="photos-label" className="text-sm font-bold text-ink">写真<span className="ml-2 text-xs font-normal text-sub">任意・{MAX_PHOTOS}枚まで</span></p>
        {photos.length > 0 && (
          <ul className="mt-2 grid grid-cols-3 gap-2">
            {photos.map((p, i) => (
              <li key={p.id} className="relative aspect-[4/3] overflow-hidden rounded-sm bg-paper">
                <Image src={p.url} alt={`写真${i + 1}`} fill unoptimized className="object-cover" />
                <button type="button" onClick={() => removePhoto(p)} aria-label={`写真${i + 1}を削除`} className="absolute right-0 top-0 flex h-11 w-11 items-start justify-end p-1.5">
                  <span aria-hidden className="flex h-6 w-6 items-center justify-center rounded-full bg-[#1b2027] text-sm leading-none text-white">×</span>
                </button>
              </li>
            ))}
          </ul>
        )}
        {photos.length < MAX_PHOTOS && (
          <label className="mt-2 flex min-h-12 cursor-pointer items-center justify-center rounded-sm border border-dashed border-sub text-[15px] font-bold text-ink hover:bg-paper has-focus-visible:outline has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-accent">
            {reading ? '読み込み中…' : '写真を追加する'}
            <input
              type="file" accept="image/*" multiple disabled={reading} aria-labelledby="photos-label" className="sr-only"
              onChange={(e) => { const files = [...(e.target.files ?? [])]; e.target.value = ''; if (files.length) void addPhotos(files); }}
            />
          </label>
        )}
        <p role="status" className="mt-2 text-sm text-accent empty:hidden">{photoNote}</p>
      </div>

      <div className="grid gap-5 border-t border-line pt-5 sm:grid-cols-2">
        <Text label="お名前・会社名" name="name" required maxLength={200} autoComplete="name" />
        <Text label="電話番号" name="phone" type="tel" required maxLength={50} autoComplete="tel" placeholder="例：090-1234-5678" />
      </div>

      <p className="text-xs leading-[1.8] text-sub">{privacy}</p>
      {error && <p role="alert" className="text-sm font-bold leading-[1.8] text-accent">{error}</p>}
      <button disabled={pending || reading} className="min-h-14 rounded-sm bg-accent px-5 text-base font-bold text-accent-ink hover:opacity-90 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:cursor-not-allowed disabled:opacity-60">
        {pending ? '送信中…' : '無料査定を申し込む'}
      </button>
    </form>
  );
}
