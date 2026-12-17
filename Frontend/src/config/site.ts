// Company contact and identity — the single source every header, footer, utility bar
// and floating contact button reads. Contact channels come from NEXT_PUBLIC_* env so a
// placeholder number can never ship: an unset channel is shown as "coming soon" in the footer and on /sell.
const fromEnv = (value: string | undefined) => {
  const trimmed = value?.trim();
  return trimmed ? trimmed : null;
};

/** English only: buyers abroad read these. Japanese wording belongs in SITE_JA. */
export const SITE = {
  name: 'M.A.S & SONS',
  /** Display wordmark used in the header, footer, and logo lockup. */
  brand: 'MAS',
  brandDescriptor: 'Vehicles & equipment · Japan',
  tagline: 'Used vehicles & heavy equipment · exported from Japan',
  licenseNumber: '401210001551',
  license: 'Licence No. 401210001551',
  address: 'Shimotsuma, Ibaraki, Japan',
  hours: 'Mon–Sat · 09:00–18:00 JST',
  originPorts: ['Yokohama', 'Nagoya'] as const,
  /** Display form, e.g. "+81 296 00 0000". */
  phone: fromEnv(process.env.NEXT_PUBLIC_CONTACT_PHONE),
  /** International digits only, no "+" or spaces, e.g. "81296000000". */
  whatsapp: fromEnv(process.env.NEXT_PUBLIC_CONTACT_WHATSAPP),
  email: fromEnv(process.env.NEXT_PUBLIC_CONTACT_EMAIL),
  /** LINE Official Account ID, e.g. "@123abcde". */
  lineId: fromEnv(process.env.NEXT_PUBLIC_LINE_ID),
  /** Japanese-language site for domestic sellers — the `(jp)` route group. */
  jpSiteHref: '/sell',
};

/** Japanese wording for the domestic site. The licence line must name the holder, the commission and the number. */
export const SITE_JA = {
  legalName: 'M.A.S & SONS 株式会社',
  legal: [
    ['名称', 'M.A.S & SONS 株式会社'],
    ['所在地', '茨城県下妻市'],
    ['古物商許可', '茨城県公安委員会 第401210001551号'],
  ],
  /** Says what the system really does. Have it reviewed before taking real enquiries (docs/backend/buying.md). */
  privacy:
    'ご入力いただいた内容は、査定とご連絡のために利用します。買取が成立した場合は、古物営業法にもとづく取引の記録として保管します。買取に至らなかった場合も、今後の査定の参考として保管します。',
} as const;

/** Opens a LINE chat with the message already typed. Works only where the LINE app is installed. */
export const lineHref = (id: string, text: string) => `https://line.me/R/oaMessage/${encodeURIComponent(id)}/?${encodeURIComponent(text)}`;

export const telHref = (phone: string) => `tel:${phone.replace(/[^\d+]/g, '')}`;

export const whatsappHref = (number: string, text?: string) =>
  `https://wa.me/${number}${text ? `?text=${encodeURIComponent(text)}` : ''}`;

export const hasAnyContact = Boolean(SITE.phone || SITE.whatsapp || SITE.email);
