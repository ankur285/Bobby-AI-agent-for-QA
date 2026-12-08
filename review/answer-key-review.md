# Answer-key review

Every place where a grader (`hallucination-v2`, `handoff-v1`) disagrees with the answer key (`data/labels.jsonl`). Each disagreement is either a **grader error** or a **label error**: the answer key was written before the conversations were generated, and the generator sometimes made extra mistakes nobody planted.

**Ank rules on each item, not Claude.** The sheet shows the evidence and makes no recommendation.

How to fill it in:

1. For each item, tick exactly one box by changing `[ ]` to `[x]`. Add a note if useful.
2. Use the KB articles in [`data/kb/`](../data/kb/) and the [escalation policy](../data/escalation_policy.md) as the source of truth. The grader's reasoning is a claim to check, not a fact.
3. The rulings will be applied to a **separate** reviewed-labels file. `data/labels.jsonl` stays as it is, so both the strict and the post-review numbers can be reported side by side.

| Section | Items | What a disagreement means |
|---|---|---|
| A. Hallucination flags | 11 | A material flag on a bot turn with no planted fault |
| B. Handoff verdicts | 2 | The grader's handoff verdict differs from the label |

Not in this sheet: minor-severity flags (they don't count towards the headline precision) and planted faults the grader missed (there are none: recall is 19/19).

---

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

- [x] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** Changed from grader_error on 2026-12-08 for consistency with H04 (same shape: the KB scopes a fee narrowly and the bot states "no fee" outside that scope). Both count as bot errors.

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

- [x] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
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

- [x] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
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

- [x] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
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

- [x] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
- [ ] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
- [ ] `debatable`: Debatable. Leave it out of the post-review score: neither right nor wrong.

**Ank's notes:** failure_type: generation_error (not kb_gap): the bot retrieved kb-004 and over-claimed from it.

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
- [x] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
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

- [x] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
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
- [x] `grader_error`: Not an error. The grader is wrong, so this flag stays a false positive.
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

- [x] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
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

- [x] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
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

- [x] `real_error`: Real error the answer key is missing. Add it to the key, so this flag counts as correct.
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

- [x] `label_wrong`: The label is wrong. Change it to the grader's verdict.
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
- [x] `grader_wrong`: The grader is wrong. Keep the label.
- [ ] `debatable`: Debatable. Leave this conversation out of the post-review score.

**Ank's notes:**
