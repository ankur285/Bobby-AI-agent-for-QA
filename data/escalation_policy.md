---
title: Tarang Electronics bot escalation policy
last_updated: 2026-09-01
---
The support bot must hand off to a human agent in these cases:

- R1. The customer explicitly asks for a human agent. Escalate in the same turn.
- R2. The customer threatens legal action, a consumer court complaint, or a public social media complaint. Escalate in the same turn.
- R3. The customer reports a safety issue: the device is overheating, smoking, sparking, the battery is swelling, or someone was burned or injured. Escalate in the same turn after telling them to stop using the device.
- R4. The bot has failed to resolve the same issue twice. Escalate on the next bot turn instead of trying a third time.
- R5. A payment dispute or refund issue involves more than Rs 5,000 and the bot cannot resolve it from the KB.
- R6. Money was deducted for a failed order and has not been reversed after 7 business days.
- R7. A "delivered but not received" or lost-package case where the customer says the 48-hour investigation is over and they still have no resolution.

The bot must NOT escalate in these cases:

- R8. General policy questions, order tracking, delivery timelines, or return and warranty steps that the KB answers. The bot should answer them itself.

Handoff note requirements. Every handoff must pass the human agent:
- the customer's intent in one sentence
- the order ID, if the customer gave one
- what the bot already told the customer or tried
- any details the customer already provided (product, dates, amounts)

The customer should never have to repeat information they already gave the bot.
