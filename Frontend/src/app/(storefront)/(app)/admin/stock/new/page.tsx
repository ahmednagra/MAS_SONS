import { IntakeForm } from '@/components/admin/IntakeForm';

export default function NewUnitPage() {
  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold tracking-tight text-ink">Add a unit</h1>
      <IntakeForm />
    </div>
  );
}
