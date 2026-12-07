import { Sparkle, SparkleSignatureError, type SparkleEvent } from "@sparklecomputer/sdk";

export async function POST(request: Request) {
  const secret = process.env.SPARKLE_WEBHOOK_SECRET;
  if (!secret) throw new Error("Set SPARKLE_WEBHOOK_SECRET to receive webhooks.");

  let event: SparkleEvent;
  try {
    // The signature covers the raw body: request.json() and back wouldn't match it.
    event = await Sparkle.webhooks.verify(await request.text(), request.headers, secret);
  } catch (error) {
    if (!(error instanceof SparkleSignatureError)) throw error;
    return new Response("invalid signature", { status: 400 });
  }

  // The same event can arrive twice: in a real app, store event.id and skip the ones you have.
  if (event.type === "moment.detected") {
    console.log(event.data.kind, event.data.speaker.name, event.data.text);
  }
  return new Response(null, { status: 204 });
}
