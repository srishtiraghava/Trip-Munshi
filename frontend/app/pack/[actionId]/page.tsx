import PackView from "@/components/PackView";

export default async function PackPage({ params }: { params: Promise<{ actionId: string }> }) {
  const { actionId } = await params;
  return <PackView actionId={actionId} />;
}
