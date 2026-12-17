'use server';
import { ApiError } from '@/lib/api-result';
import { submitBuybackLeadServer } from '@/services/buyback-leads';
import { MAX_PHOTOS } from './limits';

export interface SubmitResult {
  reference?: number;
  error?: string;
}

const LABEL: Record<string, string> = {
  make: 'メーカー', model: '車種・型式', year: '年式', usage: '走行距離・稼働時間', location: '保管場所',
  message: '状態・ご希望など', name: 'お名前', phone: '電話番号',
};
const TEXT = ['submission_id', 'category', 'make', 'model', 'location', 'message', 'name', 'phone'] as const;

/** Full-width digits, commas and units are all normal ways to type a number here: "８５，０００ｋｍ", "2012年". */
const digits = (value: string) => value.normalize('NFKC').replace(/[,\s]|km|時間|h|年|式/gi, '');

export async function submitBuybackLead(formData: FormData): Promise<SubmitResult> {
  const text = (name: string) => {
    const value = formData.get(name);
    return typeof value === 'string' ? value.trim() : '';
  };
  const details: Record<string, string> = {};
  for (const name of TEXT) if (text(name)) details[name] = text(name);
  for (const name of ['year', 'usage']) if (text(name)) details[name] = digits(text(name));
  if (text('is_movable')) details.is_movable = text('is_movable');
  const photos = formData.getAll('photos').filter((p): p is File => p instanceof File && p.size > 0).slice(0, MAX_PHOTOS);

  try {
    return { reference: (await submitBuybackLeadServer(details, photos)).reference };
  } catch (error) {
    const status = error instanceof ApiError ? error.status : 0;
    if (status === 429) return { error: '現在、受付が混み合っています。時間をおいて、もう一度お試しください。' };
    if (status === 400) return { error: '写真を受け付けられませんでした。写真を減らすか、別の写真でお試しください。' };
    if (status === 422) {
      const fields = [...new Set((error as ApiError).message.split(',').map((f) => LABEL[f]).filter(Boolean))];
      return { error: fields.length ? `${fields.join('、')}をご確認ください。` : '入力内容をご確認ください。' };
    }
    return { error: '送信できませんでした。時間をおいて、もう一度お試しください。入力内容は残っています。' };
  }
}
