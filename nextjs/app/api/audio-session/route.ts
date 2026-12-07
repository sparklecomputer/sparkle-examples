import { SparkleError } from "@sparklecomputer/sdk";
import type { AudioSessionRequest } from "@sparklecomputer/sdk/browser";
import { getSparkle } from "../../../lib/sparkle";

export async function POST(request: Request) {
  const { conversationId, ...params }: AudioSessionRequest = await request.json();
  // In a real app, check here that the signed-in user may record this conversation.
  try {
    const { url } = await getSparkle().conversations.audio.createSession(conversationId, params);
    return Response.json({ url });
  } catch (error) {
    if (!(error instanceof SparkleError)) throw error;
    // recordAudio reads the status and code to decide whether to try again.
    const status = error.status >= 400 ? error.status : 502;
    return Response.json({ status, code: error.code, detail: error.detail }, { status });
  }
}
