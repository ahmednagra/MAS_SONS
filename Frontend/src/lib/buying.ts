import type { Channel, CostCategory, IdentityMethod } from '@/types/buying';
import type { User } from '@/types/auth';

export const CHANNEL_LABEL: Record<Channel, string> = {
  line: 'LINE', phone: 'Phone', web: 'Website', walk_in: 'Walk-in', referral: 'Referral', auction: 'Auction', other: 'Other',
};

export const IDENTITY_LABEL: Record<IdentityMethod, string> = {
  drivers_license: 'Driving licence (運転免許証)',
  my_number_card: 'My Number card (マイナンバーカード)',
  residence_card: 'Residence card (在留カード)',
  other_document: 'Other ID document (その他の身分証明書)',
  signed_statement: 'Signed statement (署名文書)',
  third_party_inquiry: 'Checked with a third party (第三者への照会)',
};

export const COST_LABEL: Record<CostCategory, string> = {
  transport: 'Transport', repair: 'Repair', inspection: 'Inspection', auction_fee: 'Auction fee',
  recycling_fee: 'Recycling fee', storage: 'Storage', export: 'Export', other: 'Other',
};

export const formatYen = (n: number | null | undefined) => (n == null ? '—' : `${n < 0 ? '−' : ''}¥${Math.abs(n).toLocaleString('en-US')}`);

/** For max= on date fields: staff work in Japan whatever the browser's clock says. */
export const todayInJapan = () => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Tokyo' }).format(new Date());

/** Mirrors require_buying_staff in Backend/app/Utils/Helpers.py, which is what actually enforces it. */
export const isBuyingStaff = (user: User | null) =>
  user?.user_type === 'staff' && (user.staff_role === 'admin' || user.staff_role === 'stock_manager');
