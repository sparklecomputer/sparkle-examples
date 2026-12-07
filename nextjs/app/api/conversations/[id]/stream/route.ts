import { getSparkle } from "../../../../../lib/sparkle";

export async function GET(request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  // In a real app, check here that the signed-in user may read this conversation.
  return getSparkle().conversations.relay(id, request);
}
