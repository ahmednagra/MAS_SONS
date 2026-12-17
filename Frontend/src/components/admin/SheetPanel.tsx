'use client';
import { useState, useTransition } from 'react';
import { removeSheet, setSheet } from '@/app/(storefront)/(app)/admin/photo-actions';
import { Button, Card } from '@/components/ui';
import { MAX_FILE_MB, sectionId } from '@/lib/photos';
import { shrinkImage } from '@/lib/shrink-image';
import type { AdminUnit } from '@/types/stock';
import { FileButton } from './fields';

const SHEET_MAX_EDGE = 2600; // larger than photos: the handwriting has to stay readable

export function SheetPanel({ unit }: { unit: AdminUnit }) {
  const ref = { id: unit.id, slug: unit.slug };
  const url = unit.auction_sheet_url;
  const [confirming, setConfirming] = useState(false);
  const [outcome, setOutcome] = useState<{ error?: string; message?: string }>({});
  const [pending, startTransition] = useTransition();

  function run(action: () => Promise<{ error?: string }>, done: string) {
    setOutcome({});
    startTransition(async () => {
      const result = await action().catch(() => ({ error: 'The connection was lost. Check it and try again.' }));
      startTransition(() => {
        setConfirming(false);
        setOutcome(result.error ? { error: result.error } : { message: done });
      });
    });
  }

  async function send(file: File) {
    const pdf = file.type === 'application/pdf';
    if (pdf && file.size > MAX_FILE_MB * 1024 * 1024) return { error: `This PDF is larger than ${MAX_FILE_MB} MB. Save a smaller copy and add that.` };
    const data = new FormData();
    try {
      data.set('sheet', pdf ? file : await shrinkImage(file, SHEET_MAX_EDGE), pdf ? 'sheet.pdf' : 'sheet.jpg');
    } catch {
      return { error: 'This browser can’t open that picture. Save it as JPEG or PDF and add it again.' };
    }
    return setSheet(ref, data);
  }

  return (
    <Card id={sectionId('sheet', unit.slug)} className="scroll-mt-24">
      <h2 className="text-lg font-semibold text-ink">Inspection sheet</h2>
      <p className="mt-1 max-w-prose text-sm text-sub">
        Buyers can open this file. Don’t add a registration certificate (車検証) or anything else that shows an owner’s name or address.
      </p>
      <p className="mt-4 text-sm text-ink">
        {url ? <a href={url} target="_blank" rel="noopener noreferrer" className="font-semibold text-accent underline underline-offset-2">Open the sheet</a> : 'No sheet yet.'}
      </p>
      <div className="mt-4 flex flex-wrap items-center gap-3">
        {confirming ? (
          <>
            <p className="text-sm text-ink">The file is deleted for good.</p>
            <Button type="button" autoFocus disabled={pending} onClick={() => run(() => removeSheet(ref), 'Sheet deleted.')}>Delete sheet</Button>
            <Button type="button" variant="secondary" disabled={pending} onClick={() => setConfirming(false)}>Keep it</Button>
          </>
        ) : (
          <>
            <FileButton accept="application/pdf,image/*" disabled={pending} onFiles={([file]) => run(() => send(file), 'Sheet saved.')}>
              {pending ? 'Saving…' : url ? 'Replace sheet' : 'Add a PDF or photo'}
            </FileButton>
            {url && <Button type="button" variant="ghost" disabled={pending} onClick={() => { setOutcome({}); setConfirming(true); }}>Delete sheet</Button>}
          </>
        )}
      </div>
      {outcome.error && <p role="alert" className="mt-3 text-sm text-accent">{outcome.error}</p>}
      <p role="status" className="mt-3 text-sm text-ink empty:hidden">{outcome.message}</p>
    </Card>
  );
}
