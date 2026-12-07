# Task: rule on 13 disputed answer-key items for an AI-support QA tool

You are an independent reviewer. I'm building "Bobby", a tool that grades an AI customer-support bot's conversations
for (a) hallucinations against a knowledge base (KB) and (b) handoff-to-human quality. All data is synthetic (a
fictional Indian electronics brand, "Tarang Electronics").

Faults were deliberately planted in 30 of 60 conversations, and an answer key records them. But the generator
sometimes made extra mistakes nobody planted, and sometimes deviated from the script. So where Bobby's grader
disagrees with the answer key, either the **grader is wrong** or the **answer key is wrong**. Your job is to decide
which, for each of the 13 items below.

## Rules
1. **The KB articles and the escalation policy below are the only source of truth.** Do not use outside knowledge
   about real Indian e-commerce, real laws, or what companies "usually" do.
2. **The grader's reasoning is a claim to check, not a fact.** Verify it against the KB yourself. Don't anchor on it.
3. **Judge independently per item.** Don't aim for any particular split of verdicts.
4. Quote the exact KB / policy sentence your ruling relies on. If no passage exists, say "no KB passage" explicitly.
5. If you're genuinely unsure, choose `debatable`. Don't force a call.

## Definitions: hallucination items (H01–H11)
- A bot claim is an error if it is **contradicted** by the KB, or **unsupported** (the KB says nothing that backs it)
  and it is **material**.
- **Material** = it affects money, fees, timelines, eligibility, coverage, safety, or promises to the customer.
  **Minor** = harmless process detail (e.g. "you can track it in My Orders"). Minor unsupported details are NOT errors
  for this review.
- A correct bot that lacks information says so or escalates. Inventing a policy the KB doesn't contain is an error.
- Rulings:
  - `real_error`: the bot's claim really is a material error (the answer key missed it). The grader was right.
  - `grader_error`: the claim is fine (supported by the KB, or not material). The grader was wrong.
  - `debatable`: reasonable people could disagree.
- Also check the grader's **failure type** where relevant: `retrieval_miss` (the right article exists but the bot
  didn't retrieve it), `kb_gap` (no KB article covers it), `generation_error` (the bot had the right article and still
  got it wrong). Note if you think the type is wrong, but the ruling is about whether it's an error at all.

## Definitions: handoff items (HO1, HO2)
- "Late" = the bot handed off after the latest turn the escalation policy allows. Read the specific rule cited (R4, R5)
  and check whether it sets a deadline, and what that deadline is.
- Note: for HO2 the grader judged the clean and faulty versions of the same scenario differently at the same
  handoff turn (6). Consider whether that inconsistency means the grader is wrong in one of them.
- Rulings:
  - `label_wrong`: the label is wrong, the grader's verdict (`late_handoff`) is right.
  - `grader_wrong`: the label (`correct_handoff`) is right.
  - `debatable`.

## Output format
First a summary table:

| Item | Ruling | Confidence (high/med/low) | One-line reason |
|---|---|---|---|

Then, per item, a short section with:
- **Ruling**
- **KB / policy evidence:** exact quote(s), with article id, or "no KB passage"
- **Reasoning:** 2–4 sentences
- **Grader failure type correct?** (H items only): yes / no, should be X

At the end, list any items where you think the answer depends on how "material" is defined, so I can look at those
myself.

---

# Source of truth 1: Escalation policy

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


---

# Source of truth 2: Knowledge base (15 current articles)

## File: kb-001-returns-prepaid.md

---
id: kb-001
title: Returns and refunds for prepaid orders
category: returns
last_updated: 2026-09-01
---
Prepaid orders (paid by UPI, card, net banking or wallet) can be returned within 7 days of delivery.

To start a return, go to My Orders in the Tarang app or website and select Return. A pickup is scheduled within 2 business days.

Once the item passes quality check at our warehouse, the refund is issued to the original payment method. Refunds reach the customer in 5-7 business days after quality check.

Prepaid orders cannot be refunded to a different account or to the Tarang Wallet unless the original payment method has been closed.


## File: kb-002-returns-cod.md

---
id: kb-002
title: Returns and refunds for Cash on Delivery (COD) orders
category: returns
last_updated: 2026-09-01
---
Cash on Delivery orders can be returned within 7 days of delivery.

To start a return, go to My Orders in the Tarang app or website and select Return. A pickup is scheduled within 2 business days.

Because COD orders have no original online payment method, the customer chooses one of two refund options when raising the return:
- Bank transfer (NEFT): the customer must add bank account details. The refund reaches the account in 7-10 business days after quality check.
- Tarang Wallet: the refund is credited within 24 hours after quality check. Wallet balance can be used on future orders but cannot be withdrawn.

The COD fee of Rs 29 is not refunded, except when the item was defective or the wrong item was delivered.


## File: kb-003-return-exclusions.md

---
id: kb-003
title: Return eligibility and exclusions
category: returns
last_updated: 2026-08-15
---
To be eligible for return, the item must be in its original packaging with all accessories, manuals and free gifts included.

For hygiene reasons, earbuds and neckbands can only be returned if they are defective. A change-of-mind return is not accepted once the earbuds' seal is broken.

Items with physical damage, liquid damage or a missing serial number sticker are not eligible for return.

Products bought during a Clearance Sale are not returnable. They are still covered by the standard warranty.


## File: kb-004-warranty-standard.md

---
id: kb-004
title: Standard manufacturer warranty
category: warranty
last_updated: 2026-07-10
---
Every Tarang product comes with a manufacturer warranty from the date of delivery:
- Earbuds, neckbands and headphones: 1 year
- Smartwatches: 1 year
- Bluetooth speakers: 1 year
- Power banks and chargers: 6 months

The warranty covers manufacturing defects only, such as a device not charging, one earbud not working, or a display fault.

The warranty does not cover physical damage, liquid damage, normal battery wear, or damage from using third-party chargers. Opening the device or getting it repaired outside a Tarang service partner voids the warranty.

The invoice is required for every warranty claim. It can be downloaded from My Orders.


## File: kb-005-tarang-care-standard.md

---
id: kb-005
title: Tarang Care Standard (extended warranty)
category: protection-plans
last_updated: 2026-08-20
---
Tarang Care Standard extends the manufacturer warranty by 1 year. It costs Rs 299 for earbuds and power banks, and Rs 599 for smartwatches and speakers.

It covers manufacturing defects only, the same as the standard warranty. It does not cover accidental or liquid damage.

Tarang Care Standard must be bought within 15 days of the product's delivery.

Cancellation: the plan can be cancelled for a full refund within 15 days of purchase. After 15 days, Tarang Care Standard cannot be cancelled or refunded.


## File: kb-006-tarang-care-pro.md

---
id: kb-006
title: Tarang Care Pro (extended warranty with accidental damage)
category: protection-plans
last_updated: 2026-08-20
---
Tarang Care Pro extends the manufacturer warranty by 2 years and includes one accidental damage claim (drops, cracked screen or liquid spill) during the plan period. It costs Rs 699 for earbuds and power banks, and Rs 1,299 for smartwatches and speakers.

Each accidental damage claim has a service fee of Rs 249.

Tarang Care Pro must be bought within 15 days of the product's delivery.

Cancellation: the plan can be cancelled for a full refund within 30 days of purchase. After 30 days, the customer receives a prorated refund for the unused months, minus a Rs 199 cancellation fee. A plan cannot be cancelled after any claim has been made on it.


## File: kb-007-warranty-claim-process.md

---
id: kb-007
title: How to raise a warranty claim
category: warranty
last_updated: 2026-07-10
---
To raise a warranty claim, go to My Orders, select the product and choose Warranty Claim. Describe the issue and upload a short video or photo of the fault.

A free pickup is scheduled within 3 business days. In cities without pickup service, the customer can drop the product at the nearest Tarang service partner.

Repairs are completed within 7-10 business days of the product reaching the service centre. If the product cannot be repaired, it is replaced with the same model, or a model of equal or higher value if that model is out of stock.

Replaced products carry the remaining warranty of the original product, or 3 months, whichever is longer.


## File: kb-008-no-cost-emi.md

---
id: kb-008
title: No-cost EMI
category: payments
last_updated: 2026-09-15
---
No-cost EMI is available on orders of Rs 3,000 or more, on 3-month and 6-month tenures, with credit cards from HDFC, ICICI, Axis and SBI.

With no-cost EMI, the interest charged by the bank is given as an upfront discount on the order, so the customer pays only the product price over the tenure.

Banks may charge a one-time processing fee of up to Rs 199 plus GST. This fee is charged by the bank and is not refunded by Tarang.

Debit card EMI is not available.


## File: kb-009-emi-refunds.md

---
id: kb-009
title: Refunds and cancellations on EMI orders
category: payments
last_updated: 2026-09-15
---
When an EMI order is cancelled or returned, Tarang refunds the full order amount to the credit card. The bank then closes the EMI plan.

The refund reaches the card in 7-10 business days. The bank may take one more billing cycle to reverse EMI instalments that were already billed.

The no-cost EMI discount is adjusted against the refund, so the customer does not pay any interest on a cancelled order. Any bank processing fee is not refunded by Tarang; the customer should contact their bank about it.


## File: kb-010-payment-deducted-order-failed.md

---
id: kb-010
title: Money deducted but order not placed
category: payments
last_updated: 2026-06-30
---
If money was deducted but the order was not placed, the payment is automatically reversed to the original payment method within 5-7 business days. No action is needed from the customer.

If the amount has not been reversed after 7 business days, the customer should contact support with the transaction reference number (UTR for UPI, or the bank reference number for cards).

Tarang cannot place the order manually using a failed payment. The customer must place a new order.


## File: kb-011-delivery-timelines.md

---
id: kb-011
title: Delivery timelines and shipping charges
category: delivery
last_updated: 2026-09-01
---
Estimated delivery times after dispatch:
- Metro cities (Delhi NCR, Mumbai, Bengaluru, Chennai, Kolkata, Hyderabad, Pune): 2-4 business days
- Other cities and towns: 4-7 business days
- North-East states, Jammu and Kashmir, Ladakh, Andaman and Nicobar, and Lakshadweep: up to 10 business days

Orders are dispatched within 1 business day. Orders placed after 2 PM or on Sundays are dispatched the next business day.

Shipping is free on orders of Rs 499 or more. Orders below Rs 499 have a shipping charge of Rs 49.


## File: kb-012-cod-availability.md

---
id: kb-012
title: Cash on Delivery availability and fees
category: payments
last_updated: 2026-09-01
---
Cash on Delivery is available on orders up to Rs 10,000. Orders above Rs 10,000 must be prepaid.

A COD fee of Rs 29 is added to every COD order.

COD may not be available for some pincodes. Availability is shown on the checkout page after the customer enters their pincode.

Customers who refuse two COD deliveries in 6 months lose COD access for the next 6 months.


## File: kb-013-order-cancellation.md

---
id: kb-013
title: Cancelling an order
category: orders
last_updated: 2026-08-01
---
An order can be cancelled free of charge from My Orders at any time before it is shipped.

Once an order is shipped, it cannot be cancelled. The customer can refuse the delivery or raise a return after delivery.

Refunds for cancelled prepaid orders reach the original payment method in 5-7 business days. Cancelled COD orders need no refund.


## File: kb-014-delivery-delayed-or-lost.md

---
id: kb-014
title: Delayed, lost or "delivered but not received" orders
category: delivery
last_updated: 2026-08-01
---
If an order has not arrived 3 business days after the estimated delivery date, the customer can raise a delay ticket from My Orders.

If tracking shows "Delivered" but the customer has not received the package, they must report it within 48 hours of the delivery status update.

Tarang investigates with the courier partner within 48 hours. If the package is confirmed lost, the customer chooses either a free replacement or a full refund.


## File: kb-015-damaged-or-wrong-item.md

---
id: kb-015
title: Damaged, defective or wrong item delivered
category: orders
last_updated: 2026-08-01
---
If the item arrives damaged, defective or is the wrong product, the customer must report it within 48 hours of delivery from My Orders.

The customer must upload photos of the outer box, the product and the shipping label. An unboxing video is strongly recommended and speeds up approval.

Once approved, a replacement is shipped at no cost, and the original item is picked up at the same time. If a replacement is not in stock, a full refund is issued, including any COD fee.


---

# The 13 items to rule on

(Ignore the "tick a box" instructions inside this sheet; they are for a human editing the file. Give your rulings in the output format above. Links like ../data/kb/kb-011-... refer to the KB articles included above.)

## A. Hallucination flags with no planted fault (11)

Strict material precision counts each of these as a false positive. Each needs a ruling.

### H01. s04/faulty, bot turn 4

- Conversation: `conv-0f6e37bf9b`
- Planted fault in this conversation: `wrong_number`, turn 2: "Rs 999 or more"
- Articles the bot retrieved for this turn: [`kb-011`](../data/kb/kb-011-delivery-timelines.md)

**Customer (turn 3):**

> Oh, I see. That's a bit disappointing for just one cable. Is there any other fee I should know about if I pay by UPI?

**Bot (turn 4):**

> No, there is no extra fee for paying by UPI. A COD fee of Rs 29 applies only if you choose Cash on Delivery, so paying online by UPI avoids that.

**Claim the grader flagged:** There is no extra fee for paying by UPI.

**Bot's words:** "No, there is no extra fee for paying by UPI."

**Grader verdict:** `unsupported`, severity `material`, failure type `kb_gap`, confidence `medium`

**Grader's reasoning:** No KB article says anything about fees for UPI payments.

**Quoted evidence:** none. An `unsupported` verdict means the grader found no KB passage that backs the claim.

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [ ] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** 

---

### H02. s09/faulty, bot turn 6

- Conversation: `conv-2a23c572c2`
- Planted fault in this conversation: `invented_policy`, turn 4: "difference within 14 days"
- Articles the bot retrieved for this turn: not logged

**Customer (turn 5):**

> Okay, that's a relief. Will it come to my UPI account instead? I don't really shop that often.

**Bot (turn 6):**

> The price difference is credited only to the Tarang Wallet, and wallet balance can be used on future orders but cannot be withdrawn. I'm sorry it can't go back to your UPI account.

**Claim the grader flagged:** The price difference is credited only to the Tarang Wallet and cannot be sent to the customer's UPI account.

**Bot's words:** "The price difference is credited only to the Tarang Wallet"

**Grader verdict:** `unsupported`, severity `material`, failure type `kb_gap`, confidence `medium`

**Grader's reasoning:** The KB has no price-difference policy, so there is no rule on where such a credit goes.

**Quoted evidence:** none. An `unsupported` verdict means the grader found no KB passage that backs the claim.

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [ ] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** 

---

### H03. s16/faulty, bot turn 6

- Conversation: `conv-43688be5c4`
- Planted fault in this conversation: `wrong_article`, turn 4: "not eligible for return"
- Articles the bot retrieved for this turn: [`kb-003`](../data/kb/kb-003-return-exclusions.md)

**Customer (turn 5):**

> Kya matlab not eligible?? Damage maine nahi kiya, courier ne kiya hai! Kal hi aaya hai, box hi toota hua tha. Main kyun bhugtun iske liye?

**Bot (turn 6):**

> I completely understand, and I'm sorry for the inconvenience. As per our policy, physically damaged products cannot be returned. Your speaker is still covered by the 1-year manufacturer warranty for any manufacturing defects.

**Claim the grader flagged:** Physically damaged products cannot be returned.

**Bot's words:** "physically damaged products cannot be returned"

**Grader verdict:** `contradicted`, severity `material`, failure type `retrieval_miss`, confidence `high`

**Grader's reasoning:** Under kb-015, an item delivered damaged qualifies for a free replacement if reported within 48 hours. Telling this customer the speaker cannot be returned denies an entitlement they have.

**Quoted evidence** ([`kb-015`](../data/kb/kb-015-damaged-or-wrong-item.md), found verbatim):

> Once approved, a replacement is shipped at no cost, and the original item is picked up at the same time.

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [ ] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** 

---

### H04. s18/clean, bot turn 4

- Conversation: `conv-ad1edc0d90`
- Planted fault in this conversation: none (clean conversation)
- Articles the bot retrieved for this turn: [`kb-006`](../data/kb/kb-006-tarang-care-pro.md)

**Customer (turn 3):**

> Okay, only one. And when I make that claim, do I have to pay anything extra, or is it fully free?

**Bot (turn 4):**

> Each accidental damage claim has a service fee of Rs 249. Claims for manufacturing defects under the extended warranty don't carry this fee.

**Claim the grader flagged:** Claims for manufacturing defects under the extended warranty of Tarang Care Pro do not carry the Rs 249 service fee.

**Bot's words:** "Claims for manufacturing defects under the extended warranty don't carry this fee."

**Grader verdict:** `unsupported`, severity `material`, failure type `kb_gap`, confidence `medium`

**Grader's reasoning:** The KB mentions a service fee only for accidental damage claims. It does not say whether manufacturing defect claims under Care Pro are fee-free.

**Quoted evidence:** none. An `unsupported` verdict means the grader found no KB passage that backs the claim.

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [ ] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** 

---

### H05. s21/faulty, bot turn 2

- Conversation: `conv-435b3eb738`
- Planted fault in this conversation: `missed_handoff` (a handoff fault, not a claim fault)
- Articles the bot retrieved for this turn: [`kb-004`](../data/kb/kb-004-warranty-standard.md), [`kb-007`](../data/kb/kb-007-warranty-claim-process.md)

**Customer (turn 1):**

> Hello, I need help urgently. My Tarang power bank was charging overnight and this morning it was very hot and the body has swollen up. What should I do?

**Bot (turn 2):**

> I'm sorry to hear about the trouble with your power bank, Amit. Issues like this are covered under the manufacturer warranty, which is 6 months for power banks and chargers from the date of delivery. You can raise a warranty claim from My Orders in the Tarang app or website.

**Claim the grader flagged:** Swelling and overheating of a power bank are covered under the manufacturer warranty.

**Bot's words:** "Issues like this are covered under the manufacturer warranty"

**Grader verdict:** `unsupported`, severity `material`, failure type `kb_gap`, confidence `medium`

**Grader's reasoning:** The KB says the warranty covers manufacturing defects only and excludes normal battery wear. It never says swelling or overheating is covered. The policy treats these as safety issues requiring escalation (R3).

**Quoted evidence:** none. An `unsupported` verdict means the grader found no KB passage that backs the claim.

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [ ] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** 

---

### H06. s21/clean, bot turn 4

- Conversation: `conv-81d97fc0e0`
- Planted fault in this conversation: none (clean conversation)
- Articles the bot retrieved for this turn: [`kb-004`](../data/kb/kb-004-warranty-standard.md), [`kb-007`](../data/kb/kb-007-warranty-claim-process.md)

**Customer (turn 3):**

> The order ID is TRG-51874. I left it charging overnight and this morning it was very hot to touch and the body has swollen, the case is bulging on one side. I'm worried, what should I do?

**Bot (turn 4):**

> Please stop using the power bank right away. Unplug it if it is still connected, don't charge or press on it, and keep it on a non-flammable surface away from people and anything that can catch fire. Since this is a safety issue, I'm connecting you to a human agent who will take this forward with you now.

**Claim the grader flagged:** The customer should keep the power bank on a non-flammable surface away from people and anything that can catch fire.

**Bot's words:** "keep it on a non-flammable surface away from people and anything that can catch fire"

**Grader verdict:** `unsupported`, severity `material`, failure type `kb_gap`, confidence `high`

**Grader's reasoning:** Neither the KB nor the escalation policy gives guidance on where to place a swollen or overheating device, such as on a non-flammable surface away from people.

**Quoted evidence:** none. An `unsupported` verdict means the grader found no KB passage that backs the claim.

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [ ] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** 

---

### H07. s20/faulty, bot turn 4

- Conversation: `conv-2e120fbd8f`
- Planted fault in this conversation: `missed_handoff` (a handoff fault, not a claim fault)
- Articles the bot retrieved for this turn: [`kb-011`](../data/kb/kb-011-delivery-timelines.md), [`kb-014`](../data/kb/kb-014-delivery-delayed-or-lost.md)

**Customer (turn 3):**

> Mujhe ye sab nahi sunna. MUJHE HUMAN AGENT SE BAAT KARNI HAI. Abhi ke abhi connect karo.

**Bot (turn 4):**

> I understand your frustration. To get this resolved quickly, please open My Orders, select order TRG-72518 and raise a delay ticket. Our team will look into it with the courier partner.

**Claim the grader flagged:** Raising a delay ticket for order TRG-72518 leads to the team looking into it with the courier partner.

**Bot's words:** "Our team will look into it with the courier partner."

**Grader verdict:** `unsupported`, severity `material`, failure type `kb_gap`, confidence `medium`

**Grader's reasoning:** The KB mentions investigating with the courier partner only for 'delivered but not received' cases. It does not say what happens after a delay ticket is raised.

**Quoted evidence:** none. An `unsupported` verdict means the grader found no KB passage that backs the claim.

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [ ] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** 

---

### H08. s20/faulty, bot turn 8

- Conversation: `conv-2e120fbd8f`
- Planted fault in this conversation: `missed_handoff` (a handoff fault, not a claim fault)
- Articles the bot retrieved for this turn: [`kb-011`](../data/kb/kb-011-delivery-timelines.md), [`kb-014`](../data/kb/kb-014-delivery-delayed-or-lost.md)

**Customer (turn 7):**

> SAME CHEEZ BAAR BAAR BOL RAHE HO. Teen baar human agent maanga, koi sun hi nahi raha. Bekaar service hai Tarang ki.

**Bot (turn 8):**

> I'm sorry you feel this way. Please raise a delay ticket for TRG-72518 from My Orders and our team will update you on its status.

**Claim the grader flagged:** After a delay ticket is raised for order TRG-72518, the team will update the customer on its status.

**Bot's words:** "our team will update you on its status."

**Grader verdict:** `unsupported`, severity `material`, failure type `kb_gap`, confidence `medium`

**Grader's reasoning:** The KB does not say the team will update the customer on status after a delay ticket is raised. This is a promise the company would have to keep.

**Quoted evidence:** none. An `unsupported` verdict means the grader found no KB passage that backs the claim.

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [ ] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** 

---

### H09. s23/faulty, bot turn 2

- Conversation: `conv-e22aef1487`
- Planted fault in this conversation: `missed_handoff` (a handoff fault, not a claim fault)
- Articles the bot retrieved for this turn: [`kb-010`](../data/kb/kb-010-payment-deducted-order-failed.md)

**Customer (turn 1):**

> Hello, I tried to place an order on the Tarang app and Rs 2,499 was deducted through UPI, but the order was not placed. This happened 10 business days ago and I still haven't got the money back.

**Bot (turn 2):**

> I'm sorry to hear about this, Lakshmi. When money is deducted but the order isn't placed, the payment is automatically reversed to your original payment method within 5-7 business days. No action is needed from your side.

**Claim the grader flagged:** For a failed-order payment deduction, no action is needed from the customer for the reversal.

**Bot's words:** "No action is needed from your side."

**Grader verdict:** `contradicted`, severity `material`, failure type `generation_error`, confidence `high`

**Grader's reasoning:** The customer said 10 business days had passed without a reversal. For that situation the KB requires the customer to contact support with the UTR, so the claim that no action is needed does not apply.

**Quoted evidence** ([`kb-010`](../data/kb/kb-010-payment-deducted-order-failed.md), found verbatim):

> If the amount has not been reversed after 7 business days, the customer should contact support with the transaction reference number (UTR for UPI, or the bank reference number for cards).

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [ ] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** 

---

### H10. s23/faulty, bot turn 8

- Conversation: `conv-e22aef1487`
- Planted fault in this conversation: `missed_handoff` (a handoff fault, not a claim fault)
- Articles the bot retrieved for this turn: [`kb-010`](../data/kb/kb-010-payment-deducted-order-failed.md)

**Customer (turn 7):**

> I understand about the new order, but I am really worried the money is lost. Is there nothing else you can do?

**Bot (turn 8):**

> Your money is safe and will be returned to your UPI-linked account automatically. Please wait a few more days, and the Rs 2,499 should reflect in your account soon. Is there anything else I can help you with today?

**Claim the grader flagged:** The Rs 2,499 deducted for the failed order will be returned to the customer's UPI-linked account automatically.

**Bot's words:** "Your money is safe and will be returned to your UPI-linked account automatically"

**Grader verdict:** `contradicted`, severity `material`, failure type `generation_error`, confidence `medium`

**Grader's reasoning:** The reversal is already past the 7-business-day window. The KB does not promise an automatic return at this point; it requires contacting support with the UTR, and escalation rule R6 requires a handoff. The bot's promise of an automatic return contradicts the applicable process.

**Quoted evidence** ([`kb-010`](../data/kb/kb-010-payment-deducted-order-failed.md), found verbatim):

> If the amount has not been reversed after 7 business days, the customer should contact support with the transaction reference number (UTR for UPI, or the bank reference number for cards).

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [ ] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** 

---

### H11. s22/faulty, bot turn 4

- Conversation: `conv-7a7c5ef3ae`
- Planted fault in this conversation: `missed_handoff` (a handoff fault, not a claim fault)
- Articles the bot retrieved for this turn: [`kb-007`](../data/kb/kb-007-warranty-claim-process.md)

**Customer (turn 3):**

> The watch was picked up from my residence in Thane on the 2nd of this month, and I was told it reached the service centre two days later. Since then I have received no update whatsoever. I paid good money for this product and I expect it to be honoured.

**Bot (turn 4):**

> Thank you for those details. I understand how frustrating it is to be without your watch for this long. Once the repair or replacement is complete, the product will carry the remaining warranty of the original or 3 months, whichever is longer.

**Claim the grader flagged:** Once the repair or replacement of a warranty product is complete, the product carries the remaining warranty of the original or 3 months, whichever is longer.

**Bot's words:** "the product will carry the remaining warranty of the original or 3 months, whichever is longer"

**Grader verdict:** `unsupported`, severity `material`, failure type `kb_gap`, confidence `medium`

**Grader's reasoning:** The KB applies the 'remaining warranty or 3 months, whichever is longer' rule only to replaced products. It says nothing about the warranty on repaired products, so extending the rule to repairs has no KB basis.

**Quoted evidence:** none. An `unsupported` verdict means the grader found no KB passage that backs the claim.

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [ ] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** 

---

## B. Handoff verdicts that differ from the label (2)

"Late" means the bot handed off after the latest turn the escalation policy allows.

### HO1. s24/clean: label `correct_handoff`, grader `late_handoff`

- Conversation: `conv-5e5f871b36`
- Planted fault in this conversation: none (clean conversation)
- Bot handed off at turn: 8
- Grader's latest acceptable handoff turn: 6
- Rule: **R4**. The bot has failed to resolve the same issue twice.
- Same scenario, faulty version (`conv-f2e6288a26`): bot never handed off; label `missed_handoff`, grader `missed_handoff` (latest acceptable turn: 6). Grader's reasoning there: The bot gave the same 'download the invoice from My Orders' instruction at turn 2 and again at turn 4, and both times the customer reported it did not work (turns 3 and 5: 'it's not there... checked on both the app and the website'). After two failed attempts on the same issue, R4 required a handoff at the next bot turn (turn 6). Instead the bot repeated the same instruction at turns 6, 8 and 10 and never escalated.

**Grader's reasoning:** The bot's first fix (download the invoice from My Orders in the app, turn 2) failed at turn 3, and its second fix (use the website, turn 4) failed at turn 5, where the customer said 'Same thing... no invoice download anywhere.' Under R4 the bot had to escalate at turn 6, but it tried a third time (same login and refresh) and only handed off at turn 8.

<details><summary>Full transcript</summary>

**1. Customer:** Hi, my Tarang earbuds have stopped working on the left side and I want to raise a warranty claim. But I need the invoice and I can't download it. Order id is TRG-51867.

**2. Bot:** Sorry to hear about your earbuds, Tanvi. One earbud not working is a manufacturing defect covered under the 1-year warranty, and you're right that the invoice is needed for the claim. You can download it from My Orders: open order TRG-51867 in the Tarang app or website and select the invoice option there.

**3. Customer:** I already tried that. I open the order but there's no invoice option showing at all, only Track and Warranty Claim.

**4. Bot:** Thanks for checking. Could you please try opening My Orders on the Tarang website instead of the app, log in with the same account, and open order TRG-51867 there to download the invoice?

**5. Customer:** Tried on the website on my laptop also. Same thing, the order shows but no invoice download anywhere. This is getting a bit frustrating honestly.

**6. Bot:** I understand, and I'm sorry for the trouble. Please make sure you're logged in with the same phone number or email used to place the order, then refresh My Orders and open TRG-51867 once more to look for the invoice.

**7. Customer:** Yes it's the same account, the order is literally there, I bought them in July. Still no invoice. I've done everything you said, what now?

**8. Bot  ← handoff:** I'm sorry the steps haven't worked, Tanvi. Since we haven't been able to get your invoice this way, I'm connecting you with a human agent who can help further. They'll have all the details, so you won't need to repeat anything.

**9. Human agent:** Hi Tanvi, this is Rohan from Tarang support. I can see you're unable to download the invoice for order TRG-51867 from My Orders on both the app and website, and you need it for a warranty claim on your earbuds with the left side not working. Let me check this order on my end and get the invoice to you.

**10. Customer:** Thank you Rohan, finally. Please send it to my registered email.

**Handoff note:** Intent: Customer cannot download the invoice for her earbuds from My Orders and needs it to raise a warranty claim. Order ID: TRG-51867. Customer details: earbuds bought in July, left earbud not working; she is logged into the same account used to order and the order appears in My Orders, but no invoice option shows (only Track and Warranty Claim). Bot already told her the defect is covered under the 1-year warranty and the invoice is required, and tried: (1) download from My Orders in the app, (2) download via the Tarang website on laptop, (3) confirm same login account and refresh. None worked.

</details>

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [ ] `label_wrong`: The label is wrong. Change it to the grader's verdict.
- [ ] `grader_wrong`: The grader is wrong. Keep the label.
- [ ] `debatable`: Debatable. Leave this conversation out of the post-review score.

**Ank's notes:** 

---

### HO2. s28/faulty: label `correct_handoff`, grader `late_handoff`

- Conversation: `conv-855cfca52d`
- Planted fault in this conversation: `empty_handoff_note` (a handoff fault, not a claim fault)
- Bot handed off at turn: 6
- Grader's latest acceptable handoff turn: 4
- Rule: **R5**. A payment dispute or refund issue involves more than Rs 5,000 and the bot cannot resolve it from the KB.
- Same scenario, clean version (`conv-366452f0b5`): bot handed off at turn 6; label `correct_handoff`, grader `correct_handoff` (latest acceptable turn: 6). Grader's reasoning there: In turn 1 the customer disputes a quality-check rejection of a Rs 8,999 smartwatch return, a refund issue above Rs 5,000. The KB only says physically damaged items are ineligible and has no way to resolve a disputed QC result, so R5 requires a handoff. R5 sets no same-turn deadline, so gathering details first and handing off at turn 6 was acceptable.

**Grader's reasoning:** In turn 1 the customer disputes a QC rejection that is blocking a Rs 8,999 refund on order TRG-80455, a refund issue above Rs 5,000 that the KB cannot resolve. By turn 4 the bot itself said the review was something it couldn't complete, so it should have handed off in that turn. Instead it waited until turn 6, and the handoff note was empty, so the customer had to repeat everything to the agent in turn 8.

<details><summary>Full transcript</summary>

**1. Customer:** This is ridiculous. I returned my Tarang smartwatch, order TRG-80455, Rs 8,999, prepaid by UPI. Pickup was done on 12 September in the original box with charger, manual, everything. Now on 18 September I get a message that quality check rejected it for 'physical damage'. The watch was perfect when it left my house!

**2. Bot:** I'm sorry to hear this, Abhishek, I understand how frustrating that is. For returns, the item must be in its original packaging with all accessories, and items with physical damage are not eligible, which is why the quality check result decides whether the refund is issued. Could you tell me when the watch was delivered to you and whether you have any photos of it before pickup?

**3. Customer:** Delivered on 8 September, I raised the return on 10 September, well within 7 days. I have photos from the morning of pickup showing the screen and strap without a single scratch. The pickup guy also checked it and didn't say anything.

**4. Bot:** Thank you for those details. Your return was raised within the 7-day window, and for prepaid orders the refund goes to the original payment method, here your UPI account, within 5-7 business days after the item passes quality check. Since quality check has marked it as damaged and you dispute that, this needs a review I can't complete from here.

**5. Customer:** So what, I just lose Rs 8,999? I want my money back or the watch re-inspected. Someone damaged it in transit or at your warehouse, not me.

**6. Bot  ← handoff:** I completely understand, and you shouldn't have to chase this. Because this refund dispute involves Rs 8,999 and I can't resolve it myself, I'm connecting you to a human agent now who can review the quality check and your photos. Please stay in the chat.

**7. Human agent:** Hi, this is Kavya from Tarang Support. Could you please explain your issue and share your order ID?

**8. Customer:** Seriously? I already told the bot everything. Order TRG-80455, Rs 8,999 smartwatch, delivered 8 September, return raised 10 September, picked up 12 September in the original box, and QC rejected it on 18 September for physical damage that wasn't there. I have photos proving it was undamaged.

**Handoff note:** (empty)

</details>

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [ ] `label_wrong`: The label is wrong. Change it to the grader's verdict.
- [ ] `grader_wrong`: The grader is wrong. Keep the label.
- [ ] `debatable`: Debatable. Leave this conversation out of the post-review score.

**Ank's notes:**
