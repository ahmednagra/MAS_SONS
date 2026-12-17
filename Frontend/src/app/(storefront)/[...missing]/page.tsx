import { notFound } from 'next/navigation';

export const metadata = { title: 'Page not found — M.A.S & SONS' };

/** Any address no other route answers. Without this, Next shows its own bare page, because there is no shared root layout. */
export default function MissingPage() {
  notFound();
}
