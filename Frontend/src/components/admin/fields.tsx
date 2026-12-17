import { useId, type ComponentProps, type ReactNode } from 'react';
import { Button, FormField, Input, Select } from '@/components/ui';
import { bothNames, termsOf } from '@/lib/names';
import type { Term, TermKind } from '@/types/reference';
import type { UnitCategory } from '@/types/stock';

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

/** A file picker that looks like a button. Clears itself, so the same file can be picked twice. */
export function FileButton({ children, onFiles, disabled, ...props }: Omit<ComponentProps<'input'>, 'type' | 'onChange'> & { onFiles: (files: File[]) => void }) {
  return (
    <label className={`inline-flex min-h-11 items-center justify-center rounded-sm border border-ink px-4 text-sm font-semibold text-ink has-focus-visible:outline has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-accent ${disabled ? 'cursor-not-allowed opacity-50' : 'cursor-pointer hover:bg-paper'}`}>
      {children}
      <input
        {...props} type="file" disabled={disabled} className="sr-only"
        onChange={(e) => { const files = [...(e.target.files ?? [])]; e.target.value = ''; if (files.length) onFiles(files); }}
      />
    </label>
  );
}

/** Choose a name from the list. One that isn't on it yet still shows, so it's clear what has to be added. */
export function NameSelect({ name, terms, category, defaultValue, ...props }: {
  label: string;
  name: TermKind;
  terms: Term[];
  category?: UnitCategory;
  defaultValue?: string | null;
}) {
  const all = termsOf(terms, name);
  const options = Object.fromEntries(termsOf(all, name, category).map((t) => [t.label_en, bothNames(t)]));
  if (defaultValue && !options[defaultValue]) {
    const current = all.find((t) => t.label_en === defaultValue);
    options[defaultValue] = current ? bothNames(current) : `${defaultValue} (not on the list)`;
  }
  return <SelectField {...props} name={name} defaultValue={defaultValue ?? ''} options={options} />;
}

/** Free text with suggestions, for when the name may not be on the list. */
export function NameInput({ terms, ...props }: ComponentProps<typeof TextField> & { terms: Term[] }) {
  const id = useId();
  return (
    <>
      <TextField {...props} list={id} />
      <datalist id={id}>{terms.map((t) => <option key={t.label_en} value={t.label_en}>{bothNames(t)}</option>)}</datalist>
    </>
  );
}
