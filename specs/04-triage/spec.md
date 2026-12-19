# Spec: Ticket triage (bonus 1)

- Feature: 04 Ticket triage
- Status: Done
- Plan: specs/04-triage/plan.md
- Tasks: specs/04-triage/tasks.md

> A spec says WHAT and WHY. No code, file names or libraries.

## 1. Goal
Support staff need a fast, consistent first read of an incoming customer message. The triage command classifies one message into the client's fixed category, priority and language lists, extracts the order ID if one is present, writes a short one-line summary, and says whether a human must handle it. Safety and legal words always raise the priority in plain Python, so a model mistake can never hide an urgent risk.

## 2. User stories
- As a support agent, I want every message sorted into one of the six QuickBasket categories, so that the right team picks it up first.
- As a support manager, I want safety words (fire, smoke, shock, etc.) and legal or public-complaint words to raise priority and require a human, so that dangerous or reputational cases are never handled as routine.
- As QuickBasket, I want the order ID always in the canonical `QB-1001` form, so that different spellings never break reporting.
- As a customer, I want personal data in the triage summary hidden, so that private details are not stored or shown.

## 3. Rules
- R19: One command reads one customer message and returns a fixed-shape answer with category (R16), priority (R16), language (`english`, `urdu`, `roman_urdu`, `mixed`), order ID (canonical or none), a one-line summary, and whether a human must handle it. The answer is structured output, never free text.
- R20: The order ID is always `QB-1001` form or none. If the model misses it but the customer message contains one, the one in the message is used. Casual customer spellings (`qb1017`, `QB 1017`, `#qb-1009`) are accepted.
- R21: Safety words make priority `urgent` and require a human: fire, smoke, spark, sparks, shock, burn, burnt, poison, poisoning, vomit, vomiting, sick, hospital, aag, dhuan, dhuaan, bimar, bimaar, ulti. They match whole words only, in any capitals; "shocked" is not "shock".
- R22: Legal or public complaint words make priority at least `high` and require a human: lawyer, wakeel, court, police, legal, viral, social media, facebook, tiktok. An existing `urgent` priority is never lowered.
- R23: The summary is one line, at most 120 characters, with personal data masked; an empty model summary falls back to the masked customer message.

## 4. Acceptance criteria
- R19-a: Given the structured triage shape, when its fields are read, then it has exactly category, priority, language, order_id, summary and needs_human with the allowed values from R16/R19; an unknown category or priority is rejected by the schema.
- R19-b: Given a message and a model, when triage runs, then the model is asked once through structured output and the returned object is the final result after the plain-Python rules.
- R19-c: Given a message containing a phone, CNIC, email or card, when triage calls the model, then the model receives the R5 labels and never the raw personal data.
- R20-a: Given a model answer with a casual or missing order ID and a message containing `QB 1017` (or `#qb-1009`), when the rules run, then the result order ID is `QB-1017` (or `QB-1009`). Given no order ID in either place, then `None`.
- R21-a: Given each safety word as a whole word in any capitals, when the rules run, then priority is `urgent` and `needs_human` is true even if the model said low/normal/high or false.
- R21-b: Given the word "shocked" (not a whole safety word), when the rules run, then the model's priority is kept.
- R22-a: Given a legal or public complaint word, when the model said low or normal, then priority becomes `high` and `needs_human` is true.
- R22-b: Given a legal word and priority already `urgent`, then priority stays `urgent`; given any `urgent` result, `needs_human` is true.
- R23-a: Given a multi-line or overlong summary, when the rules run, then it is flattened to one line, masked and cut to at most 120 characters.
- R23-b: Given a blank summary, then the summary falls back to the masked, flattened customer message cut to 120 characters.
- CLI-a: Given `triage "<message>"` with settings available, then the result is printed clearly; given an empty message or missing settings, then the command reports the problem clearly without a traceback.
- Eval-a: Given the 12 support cases, when the eval runner includes triage, then each case's category is scored and reported in `evals/results.md` (target at least 9/12).

## 5. Edge cases
- Blank or whitespace-only CLI input is rejected before calling the model.
- A word that merely contains a safety word ("shocked", "burning" vs "burn" only whole word) is not a safety trigger unless it is one of the listed words as a whole word.
- Multi-word legal term "social media" matches any capitals and extra spaces.
- A summary that contains a phone number is masked before it is cut, so the cut cannot expose digits.
- The triage model is passed in; triage never creates a model or reads the API key.

## 6. Not included
- Automatic ticket creation from triage (triage only classifies; `create_ticket` stays a separate store tool).
- Storing triage results after the command exits.
- Translation of the summary; the summary stays in the message's own language.

## 7. Change log
- Initial bonus spec written after the triage bonus was built and merged into the bonus branch.
