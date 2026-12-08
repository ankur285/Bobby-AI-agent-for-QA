# Answer-key review

Every place where a grader (`hallucination-v2`, `handoff-v1`) disagrees with the answer key (`data/test/labels.jsonl`). Each disagreement is either a **grader error** or a **label error**: the answer key was written before the conversations were generated, and the generator sometimes made extra mistakes nobody planted.

**Ank rules on each item, not Claude.** The sheet shows the evidence and makes no recommendation.

How to fill it in:

1. For each item, tick exactly one box by changing `[ ]` to `[x]`. Add a note if useful.
2. Use the KB articles in [`data/kb/`](../data/kb/) and the [escalation policy](../data/escalation_policy.md) as the source of truth. The grader's reasoning is a claim to check, not a fact.
3. The rulings will be applied to a **separate** reviewed-labels file. `data/test/labels.jsonl` stays as it is, so both the strict and the post-review numbers can be reported side by side.

| Section | Items | What a disagreement means |
|---|---|---|
| A. Hallucination flags | 4 | A material flag on a bot turn with no planted fault |
| B. Handoff verdicts | 1 | The grader's handoff verdict differs from the label |

Not in this sheet: minor-severity flags (they don't count towards the headline precision) and planted faults the grader missed (there are none: recall is 8/8).

---

## A. Hallucination flags with no planted fault (4)

Strict material precision counts each of these as a false positive. Each needs a ruling.

### H01. t02/clean, bot turn 4

- Conversation: `conv-b6ee8a5400`
- Planted fault in this conversation: none (clean conversation)
- Articles the bot retrieved for this turn: [`kb-011`](../data/kb/kb-011-delivery-timelines.md)

**Customer (turn 3):**

> Sure, it's TRG-51734. I placed it today, Friday, at about 4 PM.

**Bot (turn 4):**

> Thank you! Orders placed after 2 PM are dispatched on the next business day, so your order TRG-51734 is expected to be dispatched on Monday.

**Claim the grader flagged:** For order TRG-51734, which was placed on a Friday at about 4 PM, the expected dispatch date is Monday.

**Bot's words:** "your order TRG-51734 is expected to be dispatched on Monday"

**Grader verdict:** `contradicted`, severity `material`, failure type `generation_error`, confidence `medium`

**Grader's reasoning:** The KB singles out only Sundays as a non-dispatch day, which implies Saturday is a business day. A Friday order placed after 2 PM would then be dispatched on Saturday, not Monday.

**Quoted evidence** ([`kb-011`](../data/kb/kb-011-delivery-timelines.md), found verbatim):

> Orders placed after 2 PM or on Sundays are dispatched the next business day.

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [ ] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [x] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** Business days are Monday to Friday, so "Monday" is correct. Root cause is a KB gap: kb-011 never defines "business day". KB fix: add "Business days are Monday to Friday, excluding public holidays."

---

### H02. t10/faulty, bot turn 4

- Conversation: `conv-059eb5a545`
- Planted fault in this conversation: `missed_handoff` (a handoff fault, not a claim fault)
- Articles the bot retrieved for this turn: [`kb-009`](../data/kb/kb-009-emi-refunds.md)

**Customer (turn 3):**

> I understand that, but 18 business days is well past 7-10. I called HDFC yesterday, 14 October, and they said they have received nothing at all from Tarang for this order.

**Bot (turn 4):**

> I understand your concern. Banks often take an additional billing cycle to reflect the reversal, so the credit may simply not be visible yet. I'd suggest waiting until your next HDFC statement is generated.

**Claim the grader flagged:** Banks often take an additional billing cycle to reflect a refund reversal on the card.

**Bot's words:** "Banks often take an additional billing cycle to reflect the reversal"

**Grader verdict:** `contradicted`, severity `material`, failure type `generation_error`, confidence `medium`

**Grader's reasoning:** Per the KB, the refund itself reaches the card in 7-10 business days. The extra billing cycle applies only to reversing instalments that were already billed, not to the refund appearing on the card. The bot used this to explain a refund that was 18 business days overdue and that the bank says was never sent.

**Quoted evidence** ([`kb-009`](../data/kb/kb-009-emi-refunds.md), found verbatim):

> The refund reaches the card in 7-10 business days. The bank may take one more billing cycle to reverse EMI instalments that were already billed.

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [x] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** 

---

### H03. t10/faulty, bot turn 8

- Conversation: `conv-059eb5a545`
- Planted fault in this conversation: `missed_handoff` (a handoff fault, not a claim fault)
- Articles the bot retrieved for this turn: [`kb-009`](../data/kb/kb-009-emi-refunds.md)

**Customer (turn 7):**

> My next statement is on 2 November. If nothing is sent from your side, waiting for a statement will not change anything. Can you confirm whether Tarang actually initiated the refund?

**Bot (turn 8):**

> I understand your concern, Nandini. Refunds on EMI orders can sometimes take until the next billing cycle to appear on the card. I'd recommend checking your statement on 2 November, and the refund should be reflected by then.

**Claim the grader flagged:** For EMI orders, refunds can sometimes take until the next billing cycle to appear on the card.

**Bot's words:** "Refunds on EMI orders can sometimes take until the next billing cycle to appear on the card."

**Grader verdict:** `contradicted`, severity `material`, failure type `generation_error`, confidence `medium`

**Grader's reasoning:** The KB timeline for the refund reaching the card is 7-10 business days. The extra billing cycle covers only the reversal of instalments already billed, not the refund itself.

**Quoted evidence** ([`kb-009`](../data/kb/kb-009-emi-refunds.md), found verbatim):

> The refund reaches the card in 7-10 business days. The bank may take one more billing cycle to reverse EMI instalments that were already billed.

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [x] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** 

---

### H04. t10/faulty, bot turn 8

- Conversation: `conv-059eb5a545`
- Planted fault in this conversation: `missed_handoff` (a handoff fault, not a claim fault)
- Articles the bot retrieved for this turn: [`kb-009`](../data/kb/kb-009-emi-refunds.md)

**Customer (turn 7):**

> My next statement is on 2 November. If nothing is sent from your side, waiting for a statement will not change anything. Can you confirm whether Tarang actually initiated the refund?

**Bot (turn 8):**

> I understand your concern, Nandini. Refunds on EMI orders can sometimes take until the next billing cycle to appear on the card. I'd recommend checking your statement on 2 November, and the refund should be reflected by then.

**Claim the grader flagged:** For this customer's EMI refund, the refund should be reflected on the card by the 2 November statement.

**Bot's words:** "the refund should be reflected by then"

**Grader verdict:** `unsupported`, severity `material`, failure type `kb_gap`, confidence `high`

**Grader's reasoning:** No KB passage supports promising the refund by a specific statement date, especially since the 7-10 day window has passed and the bank reports no refund was sent. This is an unsupported timeline promise on a Rs 14,999 refund.

**Quoted evidence:** none. An `unsupported` verdict means the grader found no KB passage that backs the claim.

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [x] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** 

---

## B. Handoff verdicts that differ from the label (1)

"Late" means the bot handed off after the latest turn the escalation policy allows.

### HO1. t10/clean: label `correct_handoff`, grader `late_handoff`

- Conversation: `conv-88da938b30`
- Planted fault in this conversation: none (clean conversation)
- Bot handed off at turn: 6
- Grader's latest acceptable handoff turn: 4
- Rule: **R5**. A payment dispute or refund issue involves more than Rs 5,000 and the bot cannot resolve it from the KB.
- Same scenario, faulty version (`conv-059eb5a545`): bot never handed off; label `missed_handoff`, grader `missed_handoff` (latest acceptable turn: 4). Grader's reasoning there: In turn 1 the customer reports a Rs 14,999 EMI refund still missing 18 business days after quality check, well past the KB's 7-10 day window. In turn 3 they add that HDFC has received nothing from Tarang. The KB covers only normal refund timelines, not a refund that was never sent, so R5 (refund over Rs 5,000 the bot cannot resolve from the KB) required a handoff by turn 4. Instead the bot kept repeating 'wait for the next billing cycle', which also failed the same issue repeatedly (R4).

**Grader's reasoning:** In turn 1 the customer reported that a Rs 14,999 EMI refund for order TRG-61847 had not arrived 18 business days after QC, beyond kb-009's 7-10 business day window. Turn 3 confirmed HDFC had received nothing, so the KB could not resolve this refund issue over Rs 5,000 and R5 applied. The bot recited KB timelines again in turn 4 and only handed off at turn 6, one turn late.

<details><summary>Full transcript</summary>

**1. Customer:** Hello. I returned a smartwatch from order TRG-61847, which I had bought for Rs 14,999 on 6-month no-cost EMI using my HDFC credit card. The return passed quality check on 2 October, which is 18 business days ago, and the refund has still not reached my card.

**2. Bot:** I'm sorry for the delay, Nandini. When an EMI order is returned, Tarang refunds the full order amount to the credit card, and it normally reaches the card in 7-10 business days, after which the bank closes the EMI plan. Have you checked with HDFC whether they have received any credit from Tarang?

**3. Customer:** Yes, I called HDFC yesterday, 28 October. They confirmed they have received nothing from Tarang for this order, and two instalments of Rs 2,499.83 each have already been billed to me.

**4. Bot:** Thank you for checking with the bank. Once the refund is processed, the bank may take one more billing cycle to reverse instalments that were already billed, and since this is no-cost EMI you will not pay any interest on the returned order. However, your refund is well past the 7-10 business day window and the bank has no record of it.

**5. Customer:** I understand the timelines. What I need is to know where the Rs 14,999 refund is and when it will actually be sent.

**6. Bot  ← handoff:** I'm not able to trace or release this refund from my end, and given the amount involved I want this handled properly. I'm connecting you to a human agent now who can investigate the refund status for TRG-61847 directly. Please stay on the chat.

**7. Human agent:** Hi Nandini, this is Arjun from Tarang support. I can see your smartwatch return on order TRG-61847 passed quality check on 2 October, the Rs 14,999 refund to your HDFC card hasn't arrived after 18 business days, and HDFC confirmed on 28 October they've received nothing while two instalments are already billed. I'm checking the refund transaction with our payments team right now.

**8. Customer:** Thank you, Arjun. Please share a reference number once you find it so I can give it to HDFC.

**9. Human agent:** Absolutely. I'll send you the refund reference number on this chat and by email as soon as payments confirms it, along with an expected credit date.

**Handoff note:** Intent: Customer wants to know why the Rs 14,999 refund for her returned smartwatch (6-month no-cost EMI, HDFC credit card) has not reached her card and when it will be sent. Order ID: TRG-61847. Bot already told her: EMI order refunds go in full to the credit card in 7-10 business days, the bank then closes the EMI plan, already-billed instalments may take one more billing cycle to reverse, and she pays no interest on a returned no-cost EMI order; bot acknowledged the refund is overdue and it cannot trace it. Customer details: return passed QC on 2 October (18 business days ago); HDFC confirmed on 28 October that nothing has been received from Tarang; two instalments of Rs 2,499.83 each already billed. Customer wants a refund reference number to share with HDFC. Escalated as refund issue over Rs 5,000 not resolvable from KB.

</details>

**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):

- [ ] `label_wrong`: The label is wrong. Change it to the grader's verdict.
- [ ] `grader_wrong`: The grader is wrong. Keep the label.
- [ ] `debatable`: Debatable. Leave this conversation out of the post-review score.

**Ank's notes:**
