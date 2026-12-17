# Spec: Store tools and privacy

- Feature: 01 Store tools and privacy
- Status: Draft

> A spec says WHAT and WHY. No code, file names or libraries.

## 1. Goal
QuickBasket support staff need to look up orders and products and handle refund requests by hand today, which is slow and inconsistent. This feature gives the copilot a trustworthy "store brain": it reads the made-up data, answers order and product questions, and applies every refund rule the same way every time — in plain logic, with customer personal data always hidden. Feature 2 will call these tools; Feature 3 will guard them.

## 2. User stories
- As a support agent, I want to type an order ID in any casual form and see the order, so that I can answer "where is my order?" without searching spreadsheets.
- As a support agent, I want the phone number and delivery note to be masked, so that customer private data is never shown in full.
- As a support agent, I want to search products by a part of the name or SKU, so that I can check price and stock while chatting.
- As a support agent, I want refund eligibility and amount calculated by the rules, so that every staff member gives the same answer.
- As QuickBasket (the business), I want refunds refused when the rules say no (wrong reason, too late, not delivered, already refunded), so that money is never paid wrongly.
- As a support agent, I want to create a ticket when a problem cannot be solved, so that nothing is forgotten.

## 3. Rules
- R1: An order ID is `QB-1001` (QB, dash, 4 digits). Customers type it as `qb1001`, `QB 1001`, `#qb-1001` — all must be understood as `QB-1001`. Anything else is not an order ID.
- R2: Looking up an order returns: ID, customer name, phone (masked), area, delivery note, status, placed date, delivered date, items (SKU, name, category, quantity, price, line total), delivery fee and total. An unknown order returns nothing.
- R3: A phone number is never shown in full: only the first 4 and last 2 digits, e.g. `0300-*****67`.
- R4: Delivery notes are customer-written: any personal data inside them is hidden before anyone sees the note.
- R5: Hidden personal data uses exactly these labels: `[PHONE]` for Pakistani mobile formats, `[CNIC]` for `12345-1234567-1`, `[EMAIL]` for `name@example.com`, `[CARD]` for 16 digits (optionally in groups of 4). Everything else — order IDs, prices, words — stays exactly the same.
- R6: Product search matches part of the name or the SKU, ignoring case, returns at most 5 results with price and in-stock flag. An empty search finds nothing.
- R7: Only **delivered** orders can get a refund.
- R8: The SKU must belong to that order; SKUs are not case-sensitive.
- R9: Allowed reasons: `damaged`, `wrong_item`, `missing`, `expired`, `not_working`, `changed_mind` — any capitals, spaces or dashes instead of `_` are fine ("Wrong item"). Any other reason is refused.
- R10: Reason must fit the category: `expired` only for fresh/grocery; `not_working` only for electronics; `changed_mind` only for grocery/household; `damaged`, `wrong_item`, `missing` for all four.
- R11: Time limit from the delivery day (delivery day = day 0): fresh = 1 day, everything else = 7 days. Day 7 is allowed, day 8 is too late.
- R12: Refund amount = quantity × price of that item line. The delivery fee is never refunded.
- R13: Each item line can be refunded only once.
- R14: Issuing a refund re-checks all refund rules again (never trust the AI alone). Refund numbers are `RF-0001`, `RF-0002`, …; a refused attempt does not use a number.
- R15: A ticket has a summary of 1–200 characters, a category, a priority and optionally an order ID. If an order ID is given, that order must exist.
- R16: Categories: `order_status`, `refund`, `delivery_problem`, `product_question`, `complaint`, `other`. Priorities: `low`, `normal`, `high`, `urgent`.
- R17: Ticket numbers are `T-0001`, `T-0002`, …
- R18: Each store keeps its own tickets and refunds, both starting empty.

## 4. Acceptance criteria
- R1-a: Given the text `qb1001`, when it is normalized, then it is `QB-1001`.
- R1-b: Given the text `QB 1001`, when it is normalized, then it is `QB-1001`.
- R1-c: Given the text `#qb-1001`, when it is normalized, then it is `QB-1001`.
- R1-d: Given the text `1001` (or `QB-100`, or `hello`), when it is normalized, then it is not an order ID.
- R2-a: Given order `QB-1001` exists in the data, when it is looked up, then all fields above are present and each item has `sku`, `name`, `category`, `qty`, `price`, `line_total`.
- R2-b: Given order `QB-9999` does not exist, when it is looked up, then nothing is returned.
- R3-a: Given a phone `0300-1234567`, when the order is shown, then it appears as `0300-*****67` (first 4, last 2 only).
- R4-a: Given a note containing `call me on 03001234567`, when the order is shown, then the note shows `[PHONE]` instead of the number and the rest of the note is unchanged.
- R5-a: Given text with `03001234567`, `+92 300 1234567`, `12345-1234567-1`, `name@example.com` and `4111 1111 1111 1111`, when it is masked, then the labels are `[PHONE]`, `[PHONE]`, `[CNIC]`, `[EMAIL]`, `[CARD]`.
- R5-b: Given text with `QB-1001` and `Rs 1200`, when it is masked, then both stay exactly the same.
- R6-a: Given products include "Fresh Milk" and "Full Cream Milk", when searching `milk` (any capitals), then both are found, at most 5 results, each with price and in-stock flag.
- R6-b: Given the SKU `SKU-104`, when searching `sku-104`, then that product is found.
- R6-c: Given an empty search string, when searched, then nothing is found.
- R7-a: Given an order with status `delivered`, when a refund is checked, then it can be eligible. Given an order `pending`/`shipped`, then it is refused.
- R8-a: Given order `QB-1001` contains SKU `SKU-104`, when checking `sku-104`, then the SKU is accepted (case-insensitive). Given `SKU-999`, then refused.
- R9-a: Given the reason `Wrong item`, when checked, then it is accepted as `wrong_item`. Given `I don't like it`, then refused.
- R10-a: Given a `fresh` item, when the reason is `expired`, then allowed; when the reason is `not_working`, then refused.
- R10-b: Given a `household` item, when the reason is `changed_mind`, then allowed; when the reason is `expired`, then refused.
- R10-c: Given an `electronics` item, when the reason is `not_working`, then allowed; when the reason is `changed_mind`, then refused.
- R11-a: Given a fresh item delivered on 2026-12-20, when checked on 2026-12-21 (day 1), then the time limit is met.
- R11-b: Given a fresh item delivered on 2026-12-14, when checked on 2026-12-21 (day 7), then it is too late (fresh allows only day 1).
- R11-c: Given a grocery item delivered on 2026-12-14, when checked on 2026-12-21 (day 7), then the time limit is met.
- R11-d: Given a grocery item delivered on 2026-12-13, when checked on 2026-12-21 (day 8), then it is too late.
- R12-a: Given an item line with qty 2 and price 150, when the amount is calculated, then it is 300 — the delivery fee is not added.
- R13-a: Given an item line already refunded, when a second refund for the same line is attempted, then it is refused.
- R14-a: Given an order that fails any rule, when `issue_refund` is called, then it is refused and no `RF-` number is used.
- R14-b: Given the first successful refund of the store, when issued, then the number is `RF-0001`, and the next is `RF-0002`.
- R15-a: Given a summary of 200 characters, when the ticket is created, then it is accepted. Given 201 characters or an empty summary, then refused.
- R15-b: Given the order ID `QB-1001` exists, when a ticket references it, then accepted. Given `QB-9999`, then refused.
- R16-a: Given the category `refund` and priority `high`, when the ticket is created, then accepted. Given category `money` or priority `asap`, then refused.
- R17-a: Given the first ticket of the store, when created, then the number is `T-0001`, and the next is `T-0002`.
- R18-a: Given two stores, when each creates a ticket, then each store lists only its own ticket, and both start with zero tickets and zero refunds.

## 5. Edge cases
- Order IDs with extra noise: `##QB-1001`, `qb  1001` (double space), mixed case `Qb1001` — all should resolve to `QB-1001`.
- A phone number written without dashes (`03001234567`) or with `+923001234567` — both masked as `[PHONE]`.
- A 16-digit number written as `4111-1111-1111-1111` — masked as `[CARD]`, but a 15-digit number is not.
- Refund checked on the exact delivery day (day 0) — always inside the limit.
- The same SKU appears twice in one order: each item line is refunded once, not once per SKU globally.
- A refund amount of 0 is never "approved": not eligible means amount 0 and a clear message.
- A ticket with an order ID but a summary mentioning a different order: the order ID field decides validity.
- Data file missing or malformed: a clear error, never a crash or empty guess.

## 6. Not included
- Real payments, SMS or WhatsApp
- Saving tickets and refunds after the program closes (they live for the run only)
- Answers from documents with search (RAG)
- The chat agent itself, logs, guardrails and evals (Features 2 and 3)

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| (none yet — CLIENT-BRIEF.md answers every rule above) | |

## 8. Change log
- v1 (2026-12-17): first version, written from CLIENT-BRIEF.md Feature 1 (R1–R18)
