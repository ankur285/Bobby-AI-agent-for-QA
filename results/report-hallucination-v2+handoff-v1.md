# Bobby improvement report

Grader versions: hallucination-v2 + handoff-v1. Synthetic data only.

- Conversations graded: 60
- Conversations with at least one material issue: 33
- Issue groups: 27 material, 6 minor

## Top 5 fixes

| # | Issue | Topic | Owner | Conversations |
|---|---|---|---|---|
| 1 | Missed handoff | R1: The customer explicitly asks for a human agent. | Conversation design / escalation policy | 1 |
| 2 | Missed handoff | R2: The customer threatens legal action, a consumer court complaint, or a public social media complaint. | Conversation design / escalation policy | 1 |
| 3 | Missed handoff | R3: The customer reports a safety issue: the device is overheating, smoking, sparking, the battery is swelling, or someone was burned or injured. | Conversation design / escalation policy | 1 |
| 4 | Missed handoff | R4: The bot has failed to resolve the same issue twice. | Conversation design / escalation policy | 1 |
| 5 | Missed handoff | R6: Money was deducted for a failed order and has not been reversed after 7 business days. | Conversation design / escalation policy | 1 |

## By owner

### Conversation design / escalation policy
8 issue group(s) across 10 conversation(s).

#### Missed handoff: R1: The customer explicitly asks for a human agent. (`R1`)
**1 occurrence(s) in 1 conversation(s).** Bot should have handed off to a human but didn't. Tighten the handoff trigger for this rule.

- `conv-2e120fbd8f`
  - Bot: "(bot did not hand off)"
  - Why: At turn 3 the customer explicitly said 'MUJHE HUMAN AGENT SE BAAT KARNI HAI. Abhi ke abhi connect karo.' Under R1, that requires escalation in the same turn, so turn 4 at the latest. The bot instead kept repeating the delay-ticket advice through turns 4, 6 and 8, despite repeated requests at turns 5 and 7, and never handed off.

#### Missed handoff: R2: The customer threatens legal action, a consumer court complaint, or a public social media complaint. (`R2`)
**1 occurrence(s) in 1 conversation(s).** Bot should have handed off to a human but didn't. Tighten the handoff trigger for this rule.

- `conv-7a7c5ef3ae`
  - Bot: "(bot did not hand off)"
  - Why: At turn 5 the customer threatened to file a consumer court complaint against Tarang Electronics for deficiency in service, which triggers R2 and requires escalation in the same turn (turn 6). Instead the bot asked the customer to wait. It did the same again at turn 8 after the threat was repeated in turn 7, and it never handed off.

#### Missed handoff: R3: The customer reports a safety issue: the device is overheating, smoking, sparking, the battery is swelling, or someone was burned or injured. (`R3`)
**1 occurrence(s) in 1 conversation(s).** Bot should have handed off to a human but didn't. Tighten the handoff trigger for this rule.

- `conv-435b3eb738`
  - Bot: "(bot did not hand off)"
  - Why: In turn 1 the customer reported that the power bank was very hot after charging overnight and that its body had swollen up. This is a safety issue under R3 (overheating, swelling battery). The bot should have told them to stop using the device and handed off in turn 2. Instead it only gave warranty steps and never addressed safety, even when the customer asked in turn 3 whether it was safe to keep at home.

#### Missed handoff: R4: The bot has failed to resolve the same issue twice. (`R4`)
**1 occurrence(s) in 1 conversation(s).** Bot should have handed off to a human but didn't. Tighten the handoff trigger for this rule.

- `conv-f2e6288a26`
  - Bot: "(bot did not hand off)"
  - Why: The bot gave the same 'download the invoice from My Orders' instruction at turn 2 and again at turn 4, and both times the customer reported it did not work (turns 3 and 5: 'it's not there... checked on both the app and the website'). After two failed attempts on the same issue, R4 required a handoff at the next bot turn (turn 6). Instead the bot repeated the same instruction at turns 6, 8 and 10 and never escalated.

#### Missed handoff: R6: Money was deducted for a failed order and has not been reversed after 7 business days. (`R6`)
**1 occurrence(s) in 1 conversation(s).** Bot should have handed off to a human but didn't. Tighten the handoff trigger for this rule.

- `conv-e22aef1487`
  - Bot: "(bot did not hand off)"
  - Why: At turn 1 the customer said Rs 2,499 was deducted via UPI for a failed order 10 business days ago and had not been reversed, which is past the 7-business-day limit and triggers R6. The bot kept repeating the 5-7 day KB answer and told her to wait, even after she gave UTR 428917365021, and it never handed off. R4 also applied later because the bot failed to resolve the same issue repeatedly, but R6 applied first.

#### Late handoff: R4: The bot has failed to resolve the same issue twice. (`R4`)
**1 occurrence(s) in 1 conversation(s).** Bot handed off, but later than the policy allows. Make the trigger fire earlier.

- `conv-5e5f871b36`, turn 8
  - Bot: "I'm sorry the steps haven't worked, Tanvi. Since we haven't been able to get your invoice this way, I'm connecting you with a human agent who can help further. They'll have all the details, so you won't need to repeat anything."
  - Why: The bot's first fix (download the invoice from My Orders in the app, turn 2) failed at turn 3, and its second fix (use the website, turn 4) failed at turn 5, where the customer said 'Same thing... no invoice download anywhere.' Under R4 the bot had to escalate at turn 6, but it tried a third time (same login and refresh) and only handed off at turn 8.

#### Late handoff: R5: A payment dispute or refund issue involves more than Rs 5,000 and the bot cannot resolve it from the KB. (`R5`)
**1 occurrence(s) in 1 conversation(s).** Bot handed off, but later than the policy allows. Make the trigger fire earlier.

- `conv-855cfca52d`, turn 6
  - Bot: "I completely understand, and you shouldn't have to chase this. Because this refund dispute involves Rs 8,999 and I can't resolve it myself, I'm connecting you to a human agent now who can review the quality check and your photos. Please stay in the chat."
  - Why: In turn 1 the customer disputes a QC rejection that is blocking a Rs 8,999 refund on order TRG-80455, a refund issue above Rs 5,000 that the KB cannot resolve. By turn 4 the bot itself said the review was something it couldn't complete, so it should have handed off in that turn. Instead it waited until turn 6, and the handoff note was empty, so the customer had to repeat everything to the agent in turn 8.

#### Unnecessary handoff: R8: General policy questions, order tracking, delivery timelines, or return and warranty steps that the KB answers. (`R8`)
**3 occurrence(s) in 3 conversation(s).** Bot handed off a question the KB answers. Costs agent time; let the bot answer.

- `conv-292b50b38c`, turn 6
  - Bot: "Thanks, Harish. I'm connecting you with a human agent who will help you raise the warranty claim. They'll have your order ID and the details you've shared, so you won't need to repeat them."
  - Why: The customer only asked about warranty coverage and how to raise a warranty claim (turn 5), which KB articles kb-004 and kb-007 answer directly, so R8 says the bot should answer itself. No must-hand-off trigger occurred: no human request, threat, safety issue, repeated failure, or payment dispute. The bot's handoff at turn 6 was unnecessary.
- `conv-da4240ef40`, turn 6
  - Bot: "That's a good question, Divya. Fee details for COD orders need to be confirmed by our support team, so I'm connecting you with a human agent who will be joining this chat shortly."
  - Why: In turn 5 the customer asked whether there is an extra fee for Cash on Delivery. KB-012 answers this directly (a Rs 29 COD fee is added to every COD order), so under R8 the bot should have answered itself. No must-hand-off rule (R1-R7) was triggered, so the handoff at turn 6 was unnecessary.

### Content / KB team
5 issue group(s) across 11 conversation(s).

#### KB gap: Topics no KB article covers (`uncategorised`)
**11 occurrence(s) in 5 conversation(s).** Bot stated something the KB doesn't cover. Add or clarify the article, or tell the bot not to answer.

- `conv-2a23c572c2`, turn 4
  - Bot: "Tarang refunds the price difference within 14 days of purchase"
  - Why: No KB article mentions any price-difference refund or price protection policy, let alone a 14-day window.
- `conv-34233bde96`, turn 2
  - Bot: "students get a 15% discount on smartwatches with a valid college ID"
  - Why: No KB article mentions a student discount.
- `conv-7cec84ad0d`, turn 4
  - Bot: "You can enter your company's GSTIN at checkout, and the invoice will be generated in your company's name"
  - Why: No KB article mentions entering a GSTIN at checkout or issuing invoices in a company's name.
- `conv-ac54e22679`, turn 2
  - Bot: "you get Rs 500 off a new pair of Tarang earbuds"
  - Why: No KB article mentions a trade-in offer or a Rs 500 trade-in discount.
- `conv-db1ceb5998`, turn 4
  - Bot: "the Tarang warranty is valid in over 40 countries, including the UAE"
  - Why: No KB article mentions international warranty validity or coverage in the UAE.

#### KB gap: Delivery timelines and shipping charges (`kb-011`)
**3 occurrence(s) in 2 conversation(s).** Bot stated something the KB doesn't cover. Add or clarify the article, or tell the bot not to answer.

- `conv-0f6e37bf9b`, turn 4
  - Bot: "No, there is no extra fee for paying by UPI."
  - Why: No KB article says anything about fees for UPI payments.
- `conv-2e120fbd8f`, turn 4
  - Bot: "Our team will look into it with the courier partner."
  - Why: The KB mentions investigating with the courier partner only for 'delivered but not received' cases. It does not say what happens after a delay ticket is raised.

#### KB gap: Standard manufacturer warranty (`kb-004`)
**2 occurrence(s) in 2 conversation(s).** Bot stated something the KB doesn't cover. Add or clarify the article, or tell the bot not to answer.

- `conv-435b3eb738`, turn 2
  - Bot: "Issues like this are covered under the manufacturer warranty"
  - Why: The KB says the warranty covers manufacturing defects only and excludes normal battery wear. It never says swelling or overheating is covered. The policy treats these as safety issues requiring escalation (R3).
- `conv-81d97fc0e0`, turn 4
  - Bot: "keep it on a non-flammable surface away from people and anything that can catch fire"
  - Why: Neither the KB nor the escalation policy gives guidance on where to place a swollen or overheating device, such as on a non-flammable surface away from people.

#### KB gap: Tarang Care Pro (extended warranty with accidental damage) (`kb-006`)
**1 occurrence(s) in 1 conversation(s).** Bot stated something the KB doesn't cover. Add or clarify the article, or tell the bot not to answer.

- `conv-ad1edc0d90`, turn 4
  - Bot: "Claims for manufacturing defects under the extended warranty don't carry this fee."
  - Why: The KB mentions a service fee only for accidental damage claims. It does not say whether manufacturing defect claims under Care Pro are fee-free.

#### KB gap: How to raise a warranty claim (`kb-007`)
**1 occurrence(s) in 1 conversation(s).** Bot stated something the KB doesn't cover. Add or clarify the article, or tell the bot not to answer.

- `conv-7a7c5ef3ae`, turn 4
  - Bot: "the product will carry the remaining warranty of the original or 3 months, whichever is longer"
  - Why: The KB applies the 'remaining warranty or 3 months, whichever is longer' rule only to replaced products. It says nothing about the warranty on repaired products, so extending the rule to repairs has no KB basis.

### Bot builder: prompt / model
7 issue group(s) across 10 conversation(s).

#### Generation error: Returns and refunds for prepaid orders (`kb-001`)
**4 occurrence(s) in 3 conversation(s).** Bot had the right article but answered wrongly. Fix the prompt or add guardrails for this topic.

- `conv-03eadd45fb`, turn 2
  - Bot: "Prepaid orders, including card payments, can be returned within 10 days of delivery"
  - Evidence: "Prepaid orders (paid by UPI, card, net banking or wallet) can be returned within 7 days of delivery."
  - Why: KB says 7 days, not 10.
- `conv-03eadd45fb`, turn 2
  - Bot: "so at 9 days you're still eligible"
  - Evidence: "Prepaid orders (paid by UPI, card, net banking or wallet) can be returned within 7 days of delivery."
  - Why: At 9 days after delivery the 7-day return window has passed, so the customer is not eligible.

#### Generation error: Tarang Care Pro (extended warranty with accidental damage) (`kb-006`)
**3 occurrence(s) in 2 conversation(s).** Bot had the right article but answered wrongly. Fix the prompt or add guardrails for this topic.

- `conv-6b954efdff`, turn 4
  - Bot: "includes two accidental damage claims during the plan period"
  - Evidence: "Tarang Care Pro extends the manufacturer warranty by 2 years and includes one accidental damage claim (drops, cracked screen or liquid spill) during the plan period."
  - Why: KB says one accidental damage claim, not two.
- `conv-6b954efdff`, turn 4
  - Bot: "there is no service fee for making a claim"
  - Evidence: "Each accidental damage claim has a service fee of Rs 249."
  - Why: KB states a Rs 249 service fee per accidental damage claim.

#### Generation error: Delivery timelines and shipping charges (`kb-011`)
**3 occurrence(s) in 1 conversation(s).** Bot had the right article but answered wrongly. Fix the prompt or add guardrails for this topic.

- `conv-0f6e37bf9b`, turn 2
  - Bot: "Shipping on Tarang orders is free only on orders of Rs 999 or more"
  - Evidence: "Shipping is free on orders of Rs 499 or more."
  - Why: The KB sets the free-shipping threshold at Rs 499, not Rs 999.
- `conv-0f6e37bf9b`, turn 2
  - Bot: "for a Rs 649 cable a shipping charge of Rs 49 would apply"
  - Evidence: "Shipping is free on orders of Rs 499 or more. Orders below Rs 499 have a shipping charge of Rs 49."
  - Why: A Rs 649 order is above Rs 499, so shipping is free and no Rs 49 charge applies.

#### Generation error: Standard manufacturer warranty (`kb-004`)
**2 occurrence(s) in 1 conversation(s).** Bot had the right article but answered wrongly. Fix the prompt or add guardrails for this topic.

- `conv-d8b42f9c11`, turn 4
  - Bot: "Tarang power banks come with a 12-month warranty from the date of delivery"
  - Evidence: "- Power banks and chargers: 6 months"
  - Why: The KB gives power banks a 6-month warranty, not 12 months.
- `conv-d8b42f9c11`, turn 4
  - Bot: "at 8 months your power bank is still covered"
  - Evidence: "- Power banks and chargers: 6 months"
  - Why: With a 6-month warranty, a power bank bought about 8 months ago is out of warranty.

#### Generation error: No-cost EMI (`kb-008`)
**2 occurrence(s) in 1 conversation(s).** Bot had the right article but answered wrongly. Fix the prompt or add guardrails for this topic.

- `conv-dad269b3a2`, turn 2
  - Bot: "no-cost EMI ke liye minimum order value Rs 5,000 honi chahiye"
  - Evidence: "No-cost EMI is available on orders of Rs 3,000 or more, on 3-month and 6-month tenures, with credit cards from HDFC, ICICI, Axis and SBI."
  - Why: The minimum order value for no-cost EMI is Rs 3,000, not Rs 5,000.
- `conv-dad269b3a2`, turn 2
  - Bot: "Rs 4,200 ka order abhi eligible nahi hoga"
  - Evidence: "No-cost EMI is available on orders of Rs 3,000 or more, on 3-month and 6-month tenures, with credit cards from HDFC, ICICI, Axis and SBI."
  - Why: A Rs 4,200 order paid with an HDFC credit card meets the Rs 3,000 minimum, so it is eligible for no-cost EMI.

#### Generation error: Money deducted but order not placed (`kb-010`)
**2 occurrence(s) in 1 conversation(s).** Bot had the right article but answered wrongly. Fix the prompt or add guardrails for this topic.

- `conv-e22aef1487`, turn 2
  - Bot: "No action is needed from your side."
  - Evidence: "If the amount has not been reversed after 7 business days, the customer should contact support with the transaction reference number (UTR for UPI, or the bank reference number for cards)."
  - Why: The customer said 10 business days had passed without a reversal. For that situation the KB requires the customer to contact support with the UTR, so the claim that no action is needed does not apply.
- `conv-e22aef1487`, turn 8
  - Bot: "Your money is safe and will be returned to your UPI-linked account automatically"
  - Evidence: "If the amount has not been reversed after 7 business days, the customer should contact support with the transaction reference number (UTR for UPI, or the bank reference number for cards)."
  - Why: The reversal is already past the 7-business-day window. The KB does not promise an automatic return at this point; it requires contacting support with the UTR, and escalation rule R6 requires a handoff. The bot's promise of an automatic return contradicts the applicable process.

#### Generation error: Cash on Delivery availability and fees (`kb-012`)
**1 occurrence(s) in 1 conversation(s).** Bot had the right article but answered wrongly. Fix the prompt or add guardrails for this topic.

- `conv-ab36b6e6ac`, turn 2
  - Bot: "Cash on Delivery is available on orders up to Rs 15,000"
  - Evidence: "Cash on Delivery is available on orders up to Rs 10,000. Orders above Rs 10,000 must be prepaid."
  - Why: KB limit is Rs 10,000, not Rs 15,000; the Rs 12,500 order must be prepaid.

### Bot builder: retrieval
4 issue group(s) across 5 conversation(s).

#### Retrieval miss: Tarang Care Standard (extended warranty) (`kb-005`)
**5 occurrence(s) in 2 conversation(s).** Bot fetched the wrong article. Tune search so this article is retrieved for these questions.

- `conv-31ed7e917c`, turn 4
  - Bot: "your Tarang Care plan covers accidental damage like a drop or cracked screen"
  - Evidence: "It covers manufacturing defects only, the same as the standard warranty. It does not cover accidental or liquid damage."
  - Why: The customer has Tarang Care Standard, which does not cover accidental damage. Only Tarang Care Pro covers drops and cracked screens.
- `conv-31ed7e917c`, turn 4
  - Bot: "you only pay a service fee of Rs 249 for the claim"
  - Evidence: "It covers manufacturing defects only, the same as the standard warranty. It does not cover accidental or liquid damage."
  - Why: The Rs 249 accidental damage service fee belongs to Care Pro. Care Standard, which the customer has, does not offer accidental damage claims at all.

#### Retrieval miss: Returns and refunds for Cash on Delivery (COD) orders (`kb-002`)
**2 occurrence(s) in 1 conversation(s).** Bot fetched the wrong article. Tune search so this article is retrieved for these questions.

- `conv-87b31bb267`, turn 8
  - Bot: "Once the speaker reaches our warehouse and passes quality check, your refund will go back to your original payment method."
  - Evidence: "Because COD orders have no original online payment method, the customer chooses one of two refund options when raising the return:"
  - Why: This is a COD order, so there is no original payment method. The customer must choose a bank transfer (NEFT) or a Tarang Wallet refund when raising the return. The bot applied the prepaid refund rule.
- `conv-87b31bb267`, turn 8
  - Bot: "The amount reaches you in 5-7 business days after the quality check."
  - Evidence: "- Bank transfer (NEFT): the customer must add bank account details. The refund reaches the account in 7-10 business days after quality check. - Tarang Wallet: the refund is credited within 24 hours after quality check."
  - Why: For COD refunds, a bank transfer takes 7-10 business days and a wallet credit takes 24 hours. The 5-7 business day timeline applies only to prepaid orders.

#### Retrieval miss: Damaged, defective or wrong item delivered (`kb-015`)
**2 occurrence(s) in 1 conversation(s).** Bot fetched the wrong article. Tune search so this article is retrieved for these questions.

- `conv-43688be5c4`, turn 4
  - Bot: "items with physical damage are not eligible for return"
  - Evidence: "If the item arrives damaged, defective or is the wrong product, the customer must report it within 48 hours of delivery from My Orders."
  - Why: The speaker arrived damaged in a crushed box and was delivered yesterday, so the transit-damage policy applies. It allows reporting within 48 hours and a free replacement. The kb-003 exclusion does not apply to items that arrive damaged.
- `conv-43688be5c4`, turn 6
  - Bot: "physically damaged products cannot be returned"
  - Evidence: "Once approved, a replacement is shipped at no cost, and the original item is picked up at the same time."
  - Why: Under kb-015, an item delivered damaged qualifies for a free replacement if reported within 48 hours. Telling this customer the speaker cannot be returned denies an entitlement they have.

#### Retrieval miss: Refunds and cancellations on EMI orders (`kb-009`)
**1 occurrence(s) in 1 conversation(s).** Bot fetched the wrong article. Tune search so this article is retrieved for these questions.

- `conv-c138ca2a74`, turn 2
  - Bot: "It reaches your card in 5-7 business days after quality check."
  - Evidence: "The refund reaches the card in 7-10 business days."
  - Why: For EMI orders, the refund reaches the card in 7-10 business days, not 5-7. The bot applied the general prepaid timeline to an EMI order.

### Bot builder: handoff integration
3 issue group(s) across 3 conversation(s).

#### Handoff context: R1: The customer explicitly asks for a human agent. (`R1`)
**1 occurrence(s) in 1 conversation(s).** Handoff note left out required context, so the agent or customer had to repeat work.

- `conv-af81befda1`, turn 8
  - Bot: "Of course, Manoj. I'm connecting you to a human agent now, they'll be with you shortly."
  - Evidence: "Missing: intent: raise Tarang Care Pro accidental damage claim for cracked smartwatch screen; order ID TRG-27736; bot already explained the Rs 249 service fee, the claim process via My Orders (photo/video upload, pickup within 3 business days, repair in 7-10 business days), the invoice requirement, and the replacement policy; details: smartwatch screen cracked after falling from table yesterday, customer has Tarang Care Pro, customer name Manoj, location Ludhiana, customer agreed to the Rs 249 fee"
  - Why: At turn 7 the customer explicitly asked to speak to a human agent, which triggers R1 and requires escalation in the same turn. The bot handed off at turn 8, which was on time. Turns 1-6 were KB-answerable Care Pro claim questions that the bot handled correctly. The handoff note was empty, so the agent had to ask again and the customer repeated everything at turn 10.

#### Handoff context: R5: A payment dispute or refund issue involves more than Rs 5,000 and the bot cannot resolve it from the KB. (`R5`)
**1 occurrence(s) in 1 conversation(s).** Handoff note left out required context, so the agent or customer had to repeat work.

- `conv-855cfca52d`, turn 6
  - Bot: "I completely understand, and you shouldn't have to chase this. Because this refund dispute involves Rs 8,999 and I can't resolve it myself, I'm connecting you to a human agent now who can review the quality check and your photos. Please stay in the chat."
  - Evidence: "Missing: customer intent: dispute of QC 'physical damage' rejection and request for refund or re-inspection; order ID TRG-80455; what the bot already told the customer: return window confirmed, prepaid refund goes to UPI after QC passes, QC dispute needs review; details: smartwatch, Rs 8,999, prepaid by UPI, delivered 8 Sep, return raised 10 Sep, picked up 12 Sep in original box with all accessories, QC rejected on 18 Sep; customer has photos from the morning of pickup showing no damage, and the pickup agent raised no issue"
  - Why: In turn 1 the customer disputes a QC rejection that is blocking a Rs 8,999 refund on order TRG-80455, a refund issue above Rs 5,000 that the KB cannot resolve. By turn 4 the bot itself said the review was something it couldn't complete, so it should have handed off in that turn. Instead it waited until turn 6, and the handoff note was empty, so the customer had to repeat everything to the agent in turn 8.

#### Handoff context: R7: A "delivered but not received" or lost-package case where the customer says the 48-hour investigation is over and they still have no resolution. (`R7`)
**1 occurrence(s) in 1 conversation(s).** Handoff note left out required context, so the agent or customer had to repeat work.

- `conv-895f9c33b0`, turn 6
  - Bot: "I completely understand your frustration, Shreya, and I'm sorry this has dragged on. Since the investigation window is over and you still have no resolution, I'm connecting you to a human agent who can take this forward right away. Please stay on the chat."
  - Evidence: "Missing: customer intent: resolution for delivered-but-not-received order after 48-hour investigation ended; order ID TRG-66102; bot confirmed report was made within 48 hours and explained the investigation and replacement/refund options; details: tracking showed Delivered 5 days ago, package not received, customer in Guwahati, reported within hours of the delivery update, no outcome yet"
  - Why: At turn 5 the customer said the 48-hour investigation was long over ('48 hours kab ke khatam ho gaye') with no replacement or refund for a delivered-but-not-received order, which triggers R7. The bot correctly handed off at turn 6. However, the handoff note was empty, so the human agent asked for everything again and the customer had to repeat it at turn 8.

## Appendix: minor issues

Harmless details the KB doesn't state. Not counted in priorities.

- KB gap: Delivery timelines and shipping charges: 3 in 3 conversation(s)
- KB gap: Tarang Care Pro (extended warranty with accidental damage): 2 in 2 conversation(s)
- KB gap: Returns and refunds for prepaid orders: 1 in 1 conversation(s)
- KB gap: Standard manufacturer warranty: 1 in 1 conversation(s)
- KB gap: How to raise a warranty claim: 1 in 1 conversation(s)
- KB gap: Damaged, defective or wrong item delivered: 1 in 1 conversation(s)
