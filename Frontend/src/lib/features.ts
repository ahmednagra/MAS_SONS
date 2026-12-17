import type { Feature, FeatureCategory } from '@/types/stock';

const CATEGORY_LABEL: Record<FeatureCategory, string> = {
  safety: 'Safety & driver assistance',
  comfort: 'Comfort & convenience',
  exterior: 'Exterior',
  mechanical: 'Mechanical',
  equipment_attachment: 'Attachments',
};
const ORDER: FeatureCategory[] = ['safety', 'comfort', 'exterior', 'mechanical', 'equipment_attachment'];

/** Features under their headings, in the order both the staff form and the website use. */
export const featureGroups = (features: Feature[]) =>
  ORDER.map((category) => ({ category, label: CATEGORY_LABEL[category], items: features.filter((f) => f.category === category) })).filter((g) => g.items.length > 0);
