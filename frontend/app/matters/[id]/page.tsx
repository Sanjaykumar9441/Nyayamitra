import { ConnectedMatterWorkspacePage } from "@/components/features/workspace-pages";

export default async function MatterWorkspace({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <ConnectedMatterWorkspacePage matterId={id} />;
}
