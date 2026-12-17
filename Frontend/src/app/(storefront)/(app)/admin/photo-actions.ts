'use server';
import { updateTag } from 'next/cache';
import { z } from 'zod';
import { runAdminAction, type SaveResult } from '@/lib/admin-action';
import { MAX_FILE_MB, MAX_UNIT_PHOTOS, PHOTO_TYPES } from '@/lib/photos';
import {
  addPhotoServer, removePhotoServer, removeSheetServer, reorderPhotosServer, restorePhotoServer, setPhotoTypeServer, setSheetServer,
} from '@/services/stock/stock.server';
import type { PhotoType } from '@/types/stock';

const Id = z.number().int().positive();
const UnitRef = z.object({ id: Id, slug: z.string().min(1).max(200) });
const Upload = z.file().min(1).max(MAX_FILE_MB * 1024 * 1024);
type UnitRef = z.infer<typeof UnitRef>;

/** Runs the change, then refreshes the public pages that show this unit's photos. */
async function change(ref: UnitRef, input: z.ZodType, value: unknown, run: (token: string) => Promise<unknown>): Promise<SaveResult> {
  if (!UnitRef.safeParse(ref).success || !input.safeParse(value).success) return { error: 'That didn’t work. Reload the page and try again.' };
  return runAdminAction(async (token) => {
    await run(token);
    updateTag(`unit:${ref.slug}`);
    updateTag('stock');
  });
}

/** One photo per call, so a lost connection loses one photo and not the whole set. */
export async function addPhoto(unit: UnitRef, data: FormData): Promise<SaveResult> {
  const photo = data.get('photo');
  const type = data.get('type');
  return change(unit, z.tuple([Upload, z.enum(PHOTO_TYPES)]), [photo, type], (token) => addPhotoServer(unit.id, photo as File, type as PhotoType, token));
}

export async function setPhotoType(unit: UnitRef, photoId: number, type: PhotoType): Promise<SaveResult> {
  return change(unit, z.tuple([Id, z.enum(PHOTO_TYPES)]), [photoId, type], (token) => setPhotoTypeServer(unit.id, photoId, type, token));
}

export async function reorderPhotos(unit: UnitRef, photoIds: number[]): Promise<SaveResult> {
  return change(unit, z.array(Id).min(1).max(MAX_UNIT_PHOTOS), photoIds, (token) => reorderPhotosServer(unit.id, photoIds, token));
}

export async function removePhoto(unit: UnitRef, photoId: number): Promise<SaveResult> {
  return change(unit, Id, photoId, (token) => removePhotoServer(unit.id, photoId, token));
}

export async function restorePhoto(unit: UnitRef, photoId: number): Promise<SaveResult> {
  return change(unit, Id, photoId, (token) => restorePhotoServer(unit.id, photoId, token));
}

export async function setSheet(unit: UnitRef, data: FormData): Promise<SaveResult> {
  const sheet = data.get('sheet');
  return change(unit, Upload, sheet, (token) => setSheetServer(unit.id, sheet as File, token));
}

export async function removeSheet(unit: UnitRef): Promise<SaveResult> {
  return change(unit, z.undefined(), undefined, (token) => removeSheetServer(unit.id, token));
}
