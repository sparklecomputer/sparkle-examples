import { call } from "../lib/call.ts";
import { getSparkle } from "../lib/sparkle.ts";

const sparkle = getSparkle();

const definition = {
  name: "customer_deadline",
  when: "The customer names a date or an event they have to be live by.",
  not_when: "Our side proposes a date, or a date comes up that the customer doesn't depend on.",
  examples: {
    fire: ["It has to be running before the school year starts."],
    skip: ["I can get you a quote by Monday."],
  },
};

// t6 is the one turn of the scripted call where Theo gives a deadline.
const trial = await sparkle.moments.evaluate({ definition, turns: call, expected: ["t6"] });
console.log(`${trial.hits}/${trial.expected} caught, ${trial.false_fires} false`);

if (trial.hits === trial.expected && trial.false_fires === 0) {
  const moment = await sparkle.moments.create(definition);
  console.log(`Created ${moment.id}, a ${moment.status}.`);
} else {
  console.log(`Not created. ${trial.suggestion ?? "Change the wording and try again."}`);
}
