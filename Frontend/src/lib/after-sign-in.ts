import type { User } from '@/types/auth';

export const homeFor = (user: Pick<User, 'user_type'> | null) => (user?.user_type === 'staff' ? '/admin/stock' : '/account');

/** The page someone was on their way to. Only our own pages: anything else could send them to a fake site after signing in. */
export const safeNext = (value: unknown) =>
  typeof value === 'string' && value.length <= 500 && /^\/(account|admin|stock)(?=[/?]|$)[\w\-./?=&%+]*$/.test(value) ? value : null;
