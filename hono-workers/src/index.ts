import {
  Sparkle,
  SparkleError,
  SparkleSignatureError,
  type Moment,
  type SparkleEvent,
  type TurnInput,
} from "@sparklecomputer/sdk";
import { Hono } from "hono";

type Bindings = {
  SPARKLE_API_KEY: string;
  SPARKLE_WEBHOOK_SECRET: string;
  SPARKLE_BASE_URL?: string;
};

const getSparkle = (env: Bindings) =>
  new Sparkle(env.SPARKLE_API_KEY, { baseUrl: env.SPARKLE_BASE_URL });

const app = new Hono<{ Bindings: Bindings }>();

app.post("/conversations", async (c) => {
  const { title } = await c.req.json<{ title: string }>();
  const { conversation } = await getSparkle(c.env).conversations.create({ title });
  return c.json({ id: conversation.id }, 201);
});

app.post("/conversations/:id/turns", async (c) => {
  const { turns } = await c.req.json<{ turns: TurnInput[] }>();
  await getSparkle(c.env).conversations.turns.send(c.req.param("id"), turns);
  return c.body(null, 202);
});

app.post("/conversations/:id/end", async (c) => {
  await getSparkle(c.env).conversations.end(c.req.param("id"));
  return c.body(null, 204);
});

app.get("/conversations/:id/stream", (c) =>
  getSparkle(c.env).conversations.relay(c.req.param("id"), c.req.raw)
);

app.post("/webhooks/sparkle", async (c) => {
  if (!c.env.SPARKLE_WEBHOOK_SECRET) throw new Error("SPARKLE_WEBHOOK_SECRET is not set.");

  let event: SparkleEvent;
  try {
    // The signature covers the raw body: c.req.json() and back wouldn't match it.
    event = await Sparkle.webhooks.verify(
      await c.req.text(),
      c.req.raw.headers,
      c.env.SPARKLE_WEBHOOK_SECRET
    );
  } catch (error) {
    if (!(error instanceof SparkleSignatureError)) throw error;
    return c.text("invalid signature", 400);
  }

  // The same event can arrive twice: in a real app, store event.id and skip the ones you have.
  if (event.type === "moment.detected") {
    // Runs after the response. Sparkle has its 2xx by then and won't retry, so put work you can't
    // lose on a Cloudflare Queue instead.
    c.executionCtx.waitUntil(followUp(event.data, c.env));
  }
  return c.body(null, 204);
});

async function followUp(moment: Moment, env: Bindings) {
  const conversation = await getSparkle(env).conversations.get(moment.conversation_id);
  console.log(`[${conversation.title}] ${moment.kind}: ${moment.text}`);
}

app.onError((error, c) => {
  if (error instanceof SparkleError) {
    const status = error.status >= 400 ? error.status : 502;
    return Response.json({ code: error.code, detail: error.detail }, { status });
  }
  console.error(error);
  return c.text("Internal Server Error", 500);
});

export default app;
