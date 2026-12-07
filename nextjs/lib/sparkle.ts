import { Sparkle } from "@sparklecomputer/sdk";

// Reads SPARKLE_API_KEY and SPARKLE_BASE_URL. Created per call: `next build` imports every route, and
// the constructor throws without a key.
export function getSparkle() {
  return new Sparkle();
}
