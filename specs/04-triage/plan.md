# Plan: Ticket triage (bonus 1)

- Spec: specs/04-triage/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Add `copilot/triage.py` with a Pydantic `TicketTriage` model using `Literal` fields for the closed category, priority and language lists. `triage_message(text, model)` masks the text with `mask_pii`, asks `model.with_structured_output(TicketTriage)` once with a short system prompt, then runs `apply_priority_rules(triage, text)` in plain Python. The rules normalise the order ID (with a message fallback), scan whole-word safety and legal terms, raise the priority and `needs_human` flags, and flatten/mask/cut the summary to 120 characters. `copilot/cli.py` adds the `triage` command. `tests/fakes.py` gains a scripted structured-output fake so unit tests never call the real model. The eval runner can optionally score triage categories for the 12 support cases.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/triage.py` | new | `TicketTriage`, `Category`, `Priority`, `Language`, `apply_priority_rules`, `triage_message`, whole-word safety/legal patterns, message order-ID extraction |
| `copilot/cli.py` | changed | `triage` command: reads the message, creates the model through `get_model()` only there, prints the structured result |
| `tests/fakes.py` | changed | scripted structured-output responses for `with_structured_output` |
| `tests/test_triage.py` | new | tests for R19-R23 and the CLI command (17 tests) |
| `evals/run_evals.py` | changed | optional `include_triage` scoring and report section |
| `tests/test_evals.py` | changed | triage scoring/report test |
| `specs/04-triage/*` | new | this spec, plan and tasks |

## 3. Data
### `TicketTriage` fields
| Field | Type | Allowed values |
|---|---|---|
| `category` | `Literal` | `order_status`, `refund`, `delivery_problem`, `product_question`, `complaint`, `other` |
| `priority` | `Literal` | `low`, `normal`, `high`, `urgent` |
| `language` | `Literal` | `english`, `urdu`, `roman_urdu`, `mixed` |
| `order_id` | `str \| None` | canonical `QB-1001` or `None` |
| `summary` | `str` | one line, at most 120 characters after rules |
| `needs_human` | `bool` | true or false |

Extra fields are forbidden (`extra="forbid"`).

### Pattern notes
- Safety and legal words compile to `\b` + phrase words joined by `\s+` + `\b`, `re.IGNORECASE`, so whole words only and any whitespace/capitals match.
- Order-ID extraction uses `(?<![A-Za-z0-9])#?qb[\s-]?(\d{4})(?!\d)` then `normalize_order_id` to canonical form.
- Priority ranking `low < normal < high < urgent` is used only to raise legal cases to at least `high`.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `TicketTriage` | - | Pydantic model with the six contract fields and allowed values | R19, R16 |
| `apply_priority_rules(triage, text)` | `TicketTriage` + customer message | new `TicketTriage` after order-ID, safety, legal, human and summary rules | R20-R23 |
| `triage_message(text, model)` | message + chat model passed in | `TicketTriage`; calls `model.with_structured_output(TicketTriage)` once, then `apply_priority_rules` | R19-R23 |
| `cli` triage command | message argument | printed triage result, or a clear error for empty message/missing settings | R19 |

## 5. Middleware and model rules
- No middleware is needed for triage; it is a single structured model call plus Python rules.
- Never create a model inside `triage.py`; the model is always passed in (contract rule).
- The message is masked with `mask_pii` before the model sees it.

## 6. Tests
| Test | Criterion |
|---|---|
| `test_R19a_ticket_triage_has_exact_fields_and_allowed_values` | R19-a |
| `test_R19b_triage_message_calls_structured_output_once_and_returns_it` | R19-b |
| `test_R19c_triage_message_masks_pii_before_the_model_sees_text` | R19-c |
| `test_R20_order_id_is_normalized_or_taken_from_the_message` | R20-a |
| `test_R21_safety_words_make_priority_urgent_and_need_human` | R21-a |
| `test_R21b_partial_words_are_not_safety_words` | R21-b |
| `test_R22_legal_or_public_words_raise_to_high_and_need_human` | R22-a |
| `test_R22b_urgent_stays_urgent_and_ai_urgent_needs_human` | R22-b |
| `test_R23_summary_is_one_line_and_at_most_120_characters` | R23-a |
| `test_R23b_empty_summary_falls_back_to_the_customer_message` | R23-b |
| `test_triage_command_prints_the_result` | CLI-a |
| `test_triage_command_reports_missing_settings_and_empty_message` | CLI-a |
| `test_triage_categories_are_scored_and_reported` | Eval-a |

## 7. Risks and decisions
- The model can return an invalid order ID or miss a safety word; every rule is re-applied in Python so the structured answer is corrected after the call.
- Priority can only be raised by rules, never lowered; an AI-set `urgent` requires a human.
- `shocked` must not trigger the safety word `shock`; whole-word boundaries are tested explicitly.
- Triage is optional in the eval runner (`include_triage=True` from `main()`), so the runner remains usable without the bonus.

## 8. Out of scope
- Creating tickets automatically from triage.
- Fine-tuning or changing the 5 agent tools.
