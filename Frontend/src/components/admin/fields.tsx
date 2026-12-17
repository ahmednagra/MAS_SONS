import type { ComponentProps, ReactNode } from 'react';
import { Button, FormField, Input, Select } from '@/components/ui';

export function TextField({ label, ...props }: ComponentProps<'input'> & { label: string; name: string }) {
  return (
    <FormField label={label}>
      <Input autoComplete="off" {...props} className="w-full disabled:opacity-60" />
    </FormField>
  );
}

export function SelectField({ label, options, empty = 'Not set', ...props }: ComponentProps<'select'> & {
  label: string;
  name: string;
  options: Record<string, string>;
  /** Text of the blank option; null leaves it out. */
  empty?: string | null;
}) {
  return (
    <FormField label={label}>
      <Select {...props} className="w-full disabled:opacity-60">
        {empty !== null && <option value="">{empty}</option>}
        {Object.entries(options).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
      </Select>
    </FormField>
  );
}

export function FieldGrid({ children }: { children: ReactNode }) {
  return <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{children}</div>;
}

export function SaveBar({ label, pending, outcome }: { label: string; pending: boolean; outcome: { error?: string; message?: string } }) {
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
      <Button disabled={pending}>{pending ? 'Saving…' : label}</Button>
      {outcome.error && <p role="alert" className="max-w-prose text-sm text-accent">{outcome.error}</p>}
      <p role="status" className="text-sm text-ink empty:hidden">{!pending && outcome.message}</p>
    </div>
  );
}
