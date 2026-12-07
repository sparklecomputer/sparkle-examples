"use client";

import type { Moment, SparkleEvent } from "@sparklecomputer/sdk";
import { recordAudio, type AudioSessionRequest } from "@sparklecomputer/sdk/browser";
import { useEffect, useRef, useState } from "react";
import { call } from "../lib/call";
import { endConversation, sendTurn, startConversation } from "./actions";

type Line = { id: string; speaker: string; text: string };

export default function Page() {
  const [conversationId, setConversationId] = useState<string>();
  const [status, setStatus] = useState<"idle" | "busy" | "live">("idle");
  const [lines, setLines] = useState<Line[]>([]);
  const [interim, setInterim] = useState("");
  const [moments, setMoments] = useState<Moment[]>([]);
  const [ended, setEnded] = useState(false);
  const [error, setError] = useState("");
  // Stops whatever is feeding the conversation: the scripted call or the microphone.
  const stopSource = useRef<() => void | Promise<void>>(undefined);

  useEffect(() => () => void stopSource.current?.(), []);

  useEffect(() => {
    if (!conversationId) return;
    const events = new EventSource(`/api/conversations/${conversationId}/stream`);
    const onEvent = ({ data }: MessageEvent<string>) => {
      const event: SparkleEvent = JSON.parse(data);
      if (event.type === "moment.detected") {
        setMoments((previous) => [...previous, event.data]);
      } else if (event.type === "conversation.ended") {
        setEnded(true);
        // EventSource reconnects whenever the server closes the stream, so close it first.
        events.close();
      }
    };
    events.addEventListener("moment.detected", onEvent);
    events.addEventListener("conversation.ended", onEvent);
    events.onerror = () => {
      if (events.readyState === EventSource.CLOSED) setError("The event stream was refused.");
    };
    return () => events.close();
  }, [conversationId]);

  async function start(title: string, feed: (id: string) => Promise<void>) {
    setStatus("busy");
    setLines([]);
    setMoments([]);
    setEnded(false);
    setError("");
    let id: string | undefined;
    try {
      id = await startConversation(title);
      setConversationId(id);
      await feed(id);
    } catch (caught) {
      setError(String(caught));
      if (id) await end(id);
      else setStatus("idle");
    }
  }

  async function end(id: string) {
    setStatus("busy");
    try {
      // The microphone's last turns arrive while it stops, so stop it before ending.
      await stopSource.current?.();
      await endConversation(id);
    } catch (caught) {
      setError(String(caught));
    } finally {
      stopSource.current = undefined;
      setInterim("");
      setStatus("idle");
    }
  }

  async function playCall(id: string) {
    let stopped = false;
    stopSource.current = () => {
      stopped = true;
    };
    setStatus("live");
    const startedAt = Date.now();
    for (const turn of call) {
      // Each turn goes out when its speaker would have finished it, as from live speech-to-text.
      const delay = startedAt + turn.end * 1000 - Date.now();
      await new Promise((resolve) => setTimeout(resolve, delay));
      if (stopped) return;
      const line = { id: turn.id, speaker: turn.name ?? turn.speaker, text: turn.text };
      setLines((previous) => [...previous, line]);
      await sendTurn(id, turn);
    }
    if (!stopped) await end(id);
  }

  async function recordMicrophone(id: string) {
    const recording = await recordAudio(id, {
      getSession,
      onInterim: setInterim,
      onTurn: (turn) => {
        const line = { id: turn.id, speaker: turn.speaker.key, text: turn.text };
        setLines((previous) => [...previous, line]);
        setInterim("");
      },
      onError: ({ code, message }) => setError(`${code}: ${message}`),
    });
    stopSource.current = () => recording.stop();
    setStatus("live");
  }

  return (
    <main>
      <h1>Sparkle + Next.js</h1>
      <button disabled={status !== "idle"} onClick={() => start("Scripted call", playCall)}>
        Play the scripted call
      </button>
      <button disabled={status !== "idle"} onClick={() => start("Microphone", recordMicrophone)}>
        Use the microphone
      </button>
      <button
        disabled={status !== "live"}
        onClick={() => conversationId && end(conversationId)}
      >
        End
      </button>
      <p role="alert">{error}</p>

      <div className="columns">
        <section>
          <h2>Transcript</h2>
          <ul>
            {lines.map((line) => (
              <li key={line.id}>
                <strong>{line.speaker}</strong> {line.text}
              </li>
            ))}
            {interim && <li className="interim">{interim}</li>}
          </ul>
        </section>
        <section>
          <h2>Moments</h2>
          <ul aria-live="polite">
            {moments.map((moment) => (
              <li key={moment.id}>
                <code>{moment.kind}</code> {moment.title ?? moment.text}
              </li>
            ))}
            {ended && <li>Conversation ended.</li>}
          </ul>
        </section>
      </div>
    </main>
  );
}

async function getSession(request: AudioSessionRequest): Promise<{ url: string }> {
  const response = await fetch("/api/audio-session", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  const body = await response.json();
  // Thrown as it came: recordAudio reads its status and code to decide whether to try again.
  if (!response.ok) throw body;
  return body;
}
