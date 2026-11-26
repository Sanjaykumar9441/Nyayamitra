import { ConnectedDraftPage } from "@/components/features/workspace-pages";

export default async function DraftDetail({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <ConnectedDraftPage draftId={id} />;
}
