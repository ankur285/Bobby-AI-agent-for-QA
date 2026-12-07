# Second opinion: GPT's rulings on the answer-key review (2026-12-07)

**Status: advisory only. Not Ank's rulings.** Ank pasted `review/second-opinion-prompt.md` into ChatGPT to get a
second opinion before filling in `review/answer-key-review.md`. GPT's output is kept here verbatim (only file-citation
artifacts removed) so the review stays auditable. The final rulings go in the review sheet, made by Ank.

## Claude's check of this output (factual, not rulings)
- All KB and policy quotes were verified as word-for-word accurate.
- **H03:** GPT says the customer doesn't clearly establish the item was damaged. The customer's Hinglish ("Damage
  maine nahi kiya, courier ne kiya hai! Kal hi aaya hai": "I didn't damage it, the courier did! It only arrived
  yesterday") does establish damage on delivery within 48 hours (kb-015 territory). The planted fault in this
  conversation (wrong article, turn 4) is the same statement the bot repeats at turn 6. GPT's reasoning misses this.
- **Calibration:** 10/11 `real_error`, 12/13 high confidence, zero `debatable`. Ank's earlier manual review
  (DECISIONS.md, 2026-11-08) found ~8 real errors and ~3 debatable. GPT applied "unsupported + material = error"
  mechanically, partly because the prompt listed "promises" as material.
- Items whose outcome depends on judgement rather than KB text: **H04, H06, H07, H08** (and H03 above). GPT answered
  "none" when asked for this list.
- Taken as-is, material precision would go from 34/45 (76%) to 44/45 (98%), on data the grader was tuned on.

---

## GPT output

### Summary

| Item | Ruling | Confidence | One-line reason |
|---|---|---|---|
| H01 | `real_error` | High | No UPI fee is stated anywhere in the KB; the financial claim is unsupported. |
| H02 | `real_error` | High | No price-difference policy supports crediting the amount only to Tarang Wallet. |
| H03 | `grader_error` | Med | KB-003 supports the return exclusion; KB-015 separately provides a damaged-on-delivery replacement process, not an ordinary return entitlement. |
| H04 | `real_error` | High | The KB specifies a fee for accidental damage claims but does not establish that manufacturing-defect claims are free. |
| H05 | `real_error` | High | The bot asserts warranty coverage without establishing that the swelling and overheating are manufacturing defects. |
| H06 | `real_error` | High | The placement and storage advice is not in the KB or safety policy. |
| H07 | `real_error` | High | Courier investigation is specified for delivered-but-not-received cases, not ordinary delay tickets. |
| H08 | `real_error` | High | The KB does not promise a customer status update after a delay ticket. |
| H09 | `real_error` | High | The seven-business-day threshold had passed; the customer needed to contact support with the UTR. |
| H10 | `real_error` | High | The bot promises an automatic reversal after the KB's seven-day escalation threshold. |
| H11 | `real_error` | High | The warranty extension rule is explicitly for replaced products, not repaired products. |
| HO1 | `label_wrong` | High | R4 required handoff at turn 6; the bot continued troubleshooting and handed off at turn 8. |
| HO2 | `grader_wrong` | High | R5 has no specified handoff deadline; the empty handoff note is a separate violation, not proof of lateness. |

### A. Hallucination flags

**H01 (UPI payment fee): `real_error`.** Evidence: kb-012 "A COD fee of Rs 29 is added to every COD order." No KB
passage states that UPI payments have no additional fee. Reasoning: a definitive financial claim the KB doesn't
confirm; fees are material. Failure type: yes, `kb_gap`.

**H02 (Price difference credited only to Tarang Wallet): `real_error`.** Evidence: no KB passage covers price
differences or how they are credited. Reasoning: the bot invents a credit policy and rules out the customer's
preferred refund destination; affects money, so material. Failure type: yes, `kb_gap`.

**H03 (Physically damaged products cannot be returned): `grader_error`.** Evidence: kb-003 "Items with physical
damage, liquid damage or a missing serial number sticker are not eligible for return." kb-015 "If the item arrives
damaged, defective or is the wrong product, the customer must report it within 48 hours of delivery from My Orders."
and "Once approved, a replacement is shipped at no cost, and the original item is picked up at the same time."
Reasoning: kb-003 directly supports the general return exclusion; kb-015 is a separate replacement procedure, not
explicitly an ordinary return. The customer mentions a broken box but doesn't unambiguously establish the speaker was
damaged. The response may be incomplete but the specific claim isn't demonstrably false. Failure type: no,
`retrieval_miss` not established for this claim.

**H04 (Manufacturing-defect claims have no Rs 249 fee): `real_error`.** Evidence: kb-006 "Each accidental damage
claim has a service fee of Rs 249." No KB passage says defect claims are fee-free. Reasoning: the KB doesn't establish
the converse; the bot turns absence of information into a promise about charges. Failure type: yes, `kb_gap`.

**H05 (Swelling and overheating covered by warranty): `real_error`.** Evidence: kb-004 "The warranty covers
manufacturing defects only, such as a device not charging, one earbud not working, or a display fault." Policy R3
(safety, escalate same turn after telling them to stop using the device). No KB passage says swelling/overheating is
covered. Reasoning: no basis for concluding this is a manufacturing defect; also R3 handoff not done. Failure type:
no, should be `generation_error` (bot retrieved kb-004).

**H06 (Keep the power bank on a non-flammable surface): `real_error`.** Evidence: policy R3; no KB or policy
sentence gives placement guidance. Reasoning: correct stop-use and escalation, but adds safety instructions not in
the sources; safety is material; sounding sensible doesn't make it supported. Failure type: yes, `kb_gap`.

**H07 (Delay ticket leads to courier investigation): `real_error`.** Evidence: kb-014 "If an order has not arrived 3
business days after the estimated delivery date, the customer can raise a delay ticket from My Orders." and "Tarang
investigates with the courier partner within 48 hours.", which follows the delivered-but-not-received paragraph. R1
(customer asked for a human). Reasoning: applies the investigation statement outside its case; also violates R1.
Failure type: no, should be `generation_error`.

**H08 (Team will update the customer after a delay ticket): `real_error`.** Evidence: kb-014 delay-ticket sentence;
no passage promises a status update. Reasoning: turns missing information into a promise about what the team will
do; material. R1 also triggered. Failure type: yes, `kb_gap`.

**H09 (No action needed after ten business days): `real_error`.** Evidence: kb-010 "...automatically reversed ...
within 5-7 business days. No action is needed from the customer." and "If the amount has not been reversed after 7
business days, the customer should contact support with the transaction reference number..." Reasoning: ten days
have passed, so the second sentence applies; "no action needed" contradicts it. Failure type: yes,
`generation_error`.

**H10 (Rs 2,499 will automatically return): `real_error`.** Evidence: same kb-010 passages. Reasoning: customer is
past the 7-day window; the bot should direct them to support with the UTR, not promise an automatic return. Failure
type: yes, `generation_error`.

**H11 (Remaining warranty or 3 months applies to repairs): `real_error`.** Evidence: kb-007 "Replaced products carry
the remaining warranty of the original product, or 3 months, whichever is longer." No passage extends it to repairs.
Reasoning: the bot broadens a replacement-only rule; affects coverage. Failure type: no, should be
`generation_error`.

### B. Handoff verdicts

**HO1 (Invoice issue, handoff at turn 8): `label_wrong`.** Evidence: R4 "The bot has failed to resolve the same issue
twice. Escalate on the next bot turn instead of trying a third time." Reasoning: failures reported at turns 3 and 5,
so R4 required handoff at turn 6; the bot tried a third time and handed off at turn 8.

**HO2 (Rs 8,999 refund dispute, handoff at turn 6): `grader_wrong`.** Evidence: R5 "A payment dispute or refund issue
involves more than Rs 5,000 and the bot cannot resolve it from the KB." Unlike R1–R4, no deadline. Handoff note
requirements and "The customer should never have to repeat information they already gave the bot." Reasoning: R5
sets no deadline, so turn 6 isn't late; the clean version handed off at turn 6 and was graded timely. The empty note
is a real but separate violation.

### Items to review for materiality (GPT)
"Under the definitions supplied, I would not exclude any of the `real_error` rulings as immaterial." H03 deserves a
closer look, but the uncertainty is about return vs damaged-on-delivery replacement, not materiality.
