import { IntakeForm } from '@/components/admin/IntakeForm';
import { getTermsServer } from '@/services/reference';

export const metadata = { title: 'Add a unit — staff' };

export default async function NewUnitPage() {
  const terms = await getTermsServer();
  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold tracking-tight text-ink">Add a unit</h1>
      <IntakeForm terms={terms} />
    </div>
  );
}
