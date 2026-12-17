import type { PhotoType } from '@/types/stock';

export const PHOTO_TYPE_LABEL: Record<PhotoType, string> = {
  exterior: 'Exterior', interior: 'Interior', engine_bay: 'Engine bay',
  undercarriage: 'Undercarriage', odometer: 'Odometer', other: 'Other',
};

/** Includes the slug because Next keeps the last pages hidden in the document, and a plain #photos could match one of those. */
export const sectionId = (section: 'photos' | 'sheet' | 'details' | 'features', slug: string) => `${section}-${slug}`;

export const PHOTO_TYPES = Object.keys(PHOTO_TYPE_LABEL) as [PhotoType, ...PhotoType[]];

// Mirror MAX_PHOTOS_PER_UNIT and MAX_UPLOAD_SIZE_BYTES in the backend.
export const MAX_UNIT_PHOTOS = 60;
export const MAX_FILE_MB = 10;
