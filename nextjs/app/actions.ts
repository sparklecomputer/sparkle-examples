"use server";

import type { TurnInput } from "@sparklecomputer/sdk";
import { getSparkle } from "../lib/sparkle";

export async function startConversation(title: string) {
  const { conversation } = await getSparkle().conversations.create({ title });
  return conversation.id;
}

export async function sendTurn(conversationId: string, turn: TurnInput) {
  await getSparkle().conversations.turns.send(conversationId, [turn]);
}

export async function endConversation(conversationId: string) {
  await getSparkle().conversations.end(conversationId);
}
