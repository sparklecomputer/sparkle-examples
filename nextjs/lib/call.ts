import type { TurnInput } from "@sparklecomputer/sdk";

const maya = { final: true, speaker: "maya", name: "Maya", channel: "mic" } as const;
const theo = { final: true, speaker: "theo", name: "Theo", channel: "remote" } as const;

// A fictional sales call. Times are seconds from the start of the conversation.
export const call: TurnInput[] = [
  { ...maya, id: "t1", start: 0, end: 2.5, text: "Hi Theo. How did the pilot go?" },
  { ...theo, id: "t2", start: 3, end: 6.5, text: "Well. Both clinics want to keep using it." },
  { ...maya, id: "t3", start: 7, end: 9.5, text: "Good to hear. How many clinics come next?" },
  { ...theo, id: "t4", start: 10, end: 13.5, text: "I think it's fourteen, but I'm not sure." },
  { ...maya, id: "t5", start: 17, end: 19.5, text: "No problem. When do you need them all running?" },
  { ...theo, id: "t6", start: 20, end: 23.5, text: "We have to be live before our audit on March 3rd." },
  { ...maya, id: "t7", start: 24, end: 27, text: "Then I'll send you a rollout plan by Thursday." },
  { ...theo, id: "t8", start: 30, end: 33.5, text: "Great. Let's go with the annual plan." },
  { ...maya, id: "t9", start: 34, end: 35.5, text: "Perfect. Talk soon." },
];
