'use client';
import { useEffect, useOptimistic, useRef, useState, useTransition } from 'react';
import { addPhoto, removePhoto, reorderPhotos, restorePhoto, setPhotoType } from '@/app/(storefront)/(app)/admin/photo-actions';
import { Button, Card, FormField, SafeImage, Select } from '@/components/ui';
import { MAX_UNIT_PHOTOS, PHOTO_TYPES, PHOTO_TYPE_LABEL, sectionId } from '@/lib/photos';
import { shrinkImage } from '@/lib/shrink-image';
import type { AdminUnit, PhotoType, UnitImage } from '@/types/stock';
import { FileButton } from './fields';

const OFFLINE = 'The connection was lost. Check it and try again.';
const plural = (n: number) => `${n} ${n === 1 ? 'photo' : 'photos'}`;
const SMALL = 'min-h-11 min-w-11 px-2! py-1!';

interface Batch { files: File[]; type: PhotoType }

export function PhotosPanel({ unit }: { unit: AdminUnit }) {
  const ref = { id: unit.id, slug: unit.slug };
  const [photos, showPhotos] = useOptimistic<UnitImage[]>(unit.images);
  const [saving, startTransition] = useTransition();
  const [type, setType] = useState<PhotoType>('exterior');
  const [sending, setSending] = useState<{ done: number; total: number }>();
  const [unsent, setUnsent] = useState<Batch>();
  const [message, setMessage] = useState<string>();
  const [error, setError] = useState<string>();
  const [removedId, setRemovedId] = useState<number>();
  const undoRef = useRef<HTMLButtonElement>(null);
  const listRef = useRef<HTMLOListElement>(null);
  const refocus = useRef<[id: number, way: 'earlier' | 'later']>(undefined);
  const room = MAX_UNIT_PHOTOS - photos.length;

  useEffect(() => { if (removedId) undoRef.current?.focus(); }, [removedId]);

  // Moving a photo moves its buttons too, and the browser drops the focus when that happens.
  useEffect(() => {
    if (!refocus.current) return;
    const [id, way] = refocus.current;
    refocus.current = undefined;
    const button = (w: string) => listRef.current?.querySelector<HTMLButtonElement>(`[data-move="${id}-${w}"]:not(:disabled)`);
    (button(way) ?? button(way === 'later' ? 'earlier' : 'later'))?.focus();
  }, [photos]);

  useEffect(() => {
    if (!sending) return;
    const warn = (e: BeforeUnloadEvent) => e.preventDefault();
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [sending]);

  function clearNotes() {
    setError(undefined);
    setMessage(undefined);
    setRemovedId(undefined);
  }

  async function send({ files, type }: Batch) {
    clearNotes();
    setUnsent(undefined);
    const batch = files.slice(0, room);
    const unreadable: string[] = [];
    let added = 0;
    for (const [i, file] of batch.entries()) {
      setSending({ done: i, total: batch.length });
      let blob: Blob;
      try {
        blob = await shrinkImage(file);
      } catch {
        unreadable.push(file.name);
        continue;
      }
      const data = new FormData();
      data.set('photo', blob, 'photo.jpg');
      data.set('type', type);
      const result = await addPhoto(ref, data).catch(() => ({ error: OFFLINE }));
      if (result.error) {
        setError(result.error);
        setUnsent({ files: batch.slice(i), type });
        break;
      }
      added += 1;
    }
    setSending(undefined);
    setMessage([
      added > 0 && `${plural(added)} added.`,
      files.length > batch.length && `A unit can have at most ${MAX_UNIT_PHOTOS} photos, so ${files.length - batch.length} weren’t added.`,
      unreadable.length > 0 && `This browser can’t open ${unreadable.join(', ')}. Save as JPEG and add again.`,
    ].filter(Boolean).join(' '));
  }

  function change(next: UnitImage[], run: () => Promise<{ error?: string }>, done: string, removed?: number) {
    clearNotes();
    startTransition(async () => {
      showPhotos(next);
      const result = await run().catch(() => ({ error: OFFLINE }));
      startTransition(() => {
        if (result.error) return setError(result.error);
        setMessage(done);
        setRemovedId(removed);
      });
    });
  }

  function move(photo: UnitImage, to: number) {
    const next = photos.filter((p) => p.id !== photo.id);
    next.splice(to, 0, photo);
    refocus.current = [photo.id, to < photos.indexOf(photo) ? 'earlier' : 'later'];
    change(next, () => reorderPhotos(ref, next.map((p) => p.id)), to === 0 ? 'This is now the main photo.' : `Moved to position ${to + 1}.`);
  }

  return (
    <Card id={sectionId('photos', unit.slug)} className="scroll-mt-24">
      <h2 className="text-lg font-semibold text-ink">Photos{photos.length > 0 && <span className="ml-2 text-sm font-normal text-sub">{photos.length}</span>}</h2>
      <p className="mt-1 max-w-prose text-sm text-sub">
        Buyers see them in this order. The first is the main photo in search results. Cover number plates, faces and
        papers that show a name.
      </p>

      {photos.length === 0 ? (
        <p className="mt-4 text-sm text-ink">No photos yet. Start with one of the whole unit from the front corner.</p>
      ) : (
        <ol ref={listRef} className="mt-4 grid grid-cols-2 gap-x-3 gap-y-5 sm:grid-cols-3 lg:grid-cols-4">
          {photos.map((photo, i) => (
            <li key={photo.id} className="flex min-w-0 flex-col gap-2">
              <div className="relative aspect-[4/3] overflow-hidden rounded-sm bg-paper">
                <SafeImage
                  src={photo.url} alt={`Photo ${i + 1}, ${PHOTO_TYPE_LABEL[photo.photo_type].toLowerCase()}`} fill sizes="(max-width: 640px) 50vw, 280px" className="object-cover"
                  fallback={<span className="flex h-full items-center justify-center p-2 text-center text-xs text-sub">This photo can’t be loaded</span>}
                />
                <span className="absolute left-2 top-2 rounded-sm bg-ink/75 px-2 py-0.5 text-xs font-semibold text-paper">{i === 0 ? 'Main' : i + 1}</span>
              </div>
              <Select
                aria-label={`Type of photo ${i + 1}`} value={photo.photo_type} disabled={!!sending} className="min-h-11 w-full"
                onChange={(e) => {
                  const to = e.target.value as PhotoType;
                  change(photos.map((p) => (p.id === photo.id ? { ...p, photo_type: to } : p)), () => setPhotoType(ref, photo.id, to), 'Photo type saved.');
                }}
              >
                {PHOTO_TYPES.map((t) => <option key={t} value={t}>{PHOTO_TYPE_LABEL[t]}</option>)}
              </Select>
              <div className="flex flex-wrap gap-1">
                <Button type="button" variant="ghost" className={SMALL} data-move={`${photo.id}-earlier`} disabled={!!sending || i === 0} onClick={() => move(photo, i - 1)} aria-label={`Move photo ${i + 1} earlier`}>←</Button>
                <Button type="button" variant="ghost" className={SMALL} data-move={`${photo.id}-later`} disabled={!!sending || i === photos.length - 1} onClick={() => move(photo, i + 1)} aria-label={`Move photo ${i + 1} later`}>→</Button>
                {i > 0 && <Button type="button" variant="ghost" className={SMALL} disabled={!!sending} onClick={() => move(photo, 0)} aria-label={`Make photo ${i + 1} the main photo`}>Main</Button>}
                <Button
                  type="button" variant="ghost" className={`${SMALL} ml-auto`} disabled={!!sending} aria-label={`Remove photo ${i + 1}`}
                  onClick={() => change(photos.filter((p) => p.id !== photo.id), () => removePhoto(ref, photo.id), 'Photo removed.', photo.id)}
                >
                  Remove
                </Button>
              </div>
            </li>
          ))}
        </ol>
      )}

      <div className="mt-5 flex flex-wrap items-center gap-3 text-sm">
        {error && <p role="alert" className="text-accent">{error}</p>}
        {unsent && <Button type="button" variant="secondary" onClick={() => void send(unsent)}>Send the other {plural(unsent.files.length)}</Button>}
        <p role="status" className="text-ink empty:hidden">
          {sending ? `Adding photo ${sending.done + 1} of ${sending.total}. Keep this page open.` : saving ? 'Saving…' : message}
        </p>
        {removedId && (
          <Button
            ref={undoRef} type="button" variant="secondary"
            onClick={() => change(photos, () => restorePhoto(ref, removedId), 'Photo put back.')}
          >
            Undo
          </Button>
        )}
      </div>

      {room > 0 ? (
        <div className="mt-4 flex flex-wrap items-end gap-3 border-t border-line pt-4">
          <FormField label="Type of the new photos">
            <Select value={type} onChange={(e) => setType(e.target.value as PhotoType)} disabled={!!sending} className="min-h-11">
              {PHOTO_TYPES.map((t) => <option key={t} value={t}>{PHOTO_TYPE_LABEL[t]}</option>)}
            </Select>
          </FormField>
          <FileButton accept="image/*" multiple disabled={!!sending || saving} onFiles={(files) => void send({ files, type })}>
            {sending ? 'Adding…' : 'Add photos'}
          </FileButton>
        </div>
      ) : (
        <p className="mt-4 border-t border-line pt-4 text-sm text-sub">This unit has {MAX_UNIT_PHOTOS} photos, which is the most it can have. Remove one to add another.</p>
      )}
    </Card>
  );
}
