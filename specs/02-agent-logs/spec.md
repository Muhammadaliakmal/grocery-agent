# Spec: Support chat agent and logs

- Feature: 02 Support chat agent and logs
- Status: Draft

> A spec says WHAT and WHY. No code, file names or libraries.

## 1. Goal
Feature 1 gave the store a trustworthy "store brain" — order lookups, product search, refund rules and tickets — but staff still call each piece by hand. This feature puts the support chat assistant in front of it: staff type a customer's message in the terminal, the assistant uses exactly the five store tools to answer from real data, remembers each chat on its own, keeps working when a tool breaks, and writes every message, tool call and error to one privacy-safe log file that staff can summarise and read.

## 2. User stories
- As a support agent, I want to type a customer's message and get an answer built from real order and product data, so that I can reply quickly and correctly.
- As a support agent, I want the assistant to remember earlier messages in the same chat and give me a fresh chat with `new`, so that conversations never get mixed up.
- As a support agent, I want to see which tools the assistant is using while it works, so that I can trust where the answer came from.
- As support staff, I want one log file of every message, tool call, decision and error with personal data hidden, so that we can spot attacks and count refunds without storing private data.
- As a support manager, I want a summary and the last few log lines from the terminal, so that I can check what happened in a chat.
- As QuickBasket, I want the model and API key chosen in settings, never written in code, so that we can switch models without editing the program.

## 3. Rules
### Chat agent
- R24: The copilot has exactly these 5 tools: `get_order` (looks up an order, R1–R4, no approval), `find_products` (searches products, R6, no approval), `check_refund` (says if an item can be refunded and how much, R7–R13, no approval), `issue_refund` (pays a refund for one item line, R14, **needs staff approval**), `create_ticket` (creates a ticket for staff, R15–R17, no approval).
- R25: The instructions include the store policies and how to behave: use tools for every order fact and never invent one; check a refund before promising it; reply in the customer's language (English, Urdu or Roman Urdu); talk only about QuickBasket; create a ticket when it cannot solve a problem.
- R26: The assistant remembers earlier messages in the same chat. Different chats share nothing. Staff can start a new chat at any time.
- R27: Staff chat with it in the terminal. While it works it shows which tools it is using. The reply appears only after all safety checks have run (Feature 3). Typing `new` starts a new chat; `exit` ends.
- R28: If a tool breaks (an error), the copilot apologises, offers a ticket, and the chat continues. It never crashes.
- R29: The AI model is chosen in the settings, never written in the code. The API key is never in the code.

### Logs
- L1: Everything goes into one log file, one line per event, in a format programs can read (JSON Lines).
- L2: Every line has the time, a level (`INFO`, `WARNING` or `ERROR`), the event name and the chat's ID.
- L3: Events:

  | Event | When | Level | Extra keys |
  |---|---|---|---|
  | `message_in` | A customer message arrives | INFO | `text`, `chars` |
  | `message_out` | The copilot replies (also with the blocked-message reply) | INFO | `text` |
  | `tool_call` | A tool runs | INFO | `tool`, `args`, `ok`, `ms` |
  | `approval` | Staff approve or reject a refund | INFO | `tool`, `decision`, `reason` |
  | `guardrail_blocked` | A customer message is blocked (G3) | WARNING | `rule`, `text` |
  | `prompt_leak_blocked` | A reply is blocked (G6) | WARNING | |
  | `chat_flagged` | A chat is flagged after 3 blocks (G4) | WARNING | `ticket_id` |
  | `error` | Something breaks | ERROR | `where`, `error` |

- L4: Personal data is hidden in every line (R5 labels). The API key is never logged. Message text is cut to at most 500 characters.
- L5: For each tool call we see the tool, its inputs, whether it worked and how long it took.
- L6: Staff decisions are logged: approve or reject, and the reason.
- L7: A summary counts: messages in, messages out, tool calls, tool errors, blocked messages (both kinds), refunds approved, refunds rejected, errors.
- L8: Staff can see the summary, and the last few log lines in an easy-to-read form, from the terminal.

## 4. Acceptance criteria
### Chat agent
- R24-a: Given an agent built with a chat model and a store, when its tools are listed, then they are exactly `get_order`, `find_products`, `check_refund`, `issue_refund`, `create_ticket`. Each tool calls the store method of the same name and returns its result to the model as text: the order (or "not found"), up to 5 products, the refund verdict, the refund number or error, the ticket number or error.
- R25-a: Given the instructions sent to the model on its first call, when they are read, then they contain the store policies (delivery, payment, cancelling, refunds, support) and the behaviour rules: tools for every order fact and never invent one, check a refund before promising it, reply in the customer's language (English, Urdu or Roman Urdu), talk only about QuickBasket, create a ticket when the problem cannot be solved.
- R26-a: Given a chat and an earlier message in it, when a second message arrives in the same chat, then the model sees the earlier messages. Given a different chat, when a message arrives, then the model sees none of the first chat's messages. Given `new`, then the next message starts with an empty history.
- R27-a: Given the staff chat, when the assistant asks for tools, then each tool step is shown while it works and the reply is printed only after the run ends. Given `new`, a new chat starts; given `exit`, the chat ends.
- R28-a: Given a tool that raises an error, when the assistant runs it, then the run does not crash: the model receives a tool error message telling it to apologise and offer a ticket, the failed call is logged with `ok` false, and the next customer message still works.
- R29-a: Given settings in the environment, when the chat model is created, then the model name, API key and requests-per-minute come from the settings (with a few retries and a rate limiter, no temperature set). Given a missing key or missing model name, then it stops with a clear error naming the setting. No key or model name appears in the code.

### Logs
- L1-a: Given several events, when they are logged, then the file holds one JSON object per line, one line per event, and a missing log folder is created.
- L2-a: Given any logged event, when its line is parsed, then it has `time` (ISO text like `2026-12-21T14:05:09`), `level`, `event`, and `thread_id` when the event happened in a chat.
- L3-a: Given each event in the table (L3), when it is logged, then it carries that level and its extra keys.
- L4-a: Given text with a phone, CNIC, email or card — at the top level or inside a dict or list — when it is logged, then the R5 labels replace it. Given a message longer than 500 characters, then `text` is cut to 500; given a `guardrail_blocked` text longer than 200, then it is cut to 200. The API key never appears in any line.
- L5-a: Given a tool call, when it finishes (success or failure), then one `tool_call` line shows `tool`, masked `args`, `ok` (true/false) and `ms` (milliseconds).
- L6-a: Given an `approval` event, when it is logged, then it shows `tool`, `decision` (`approve`, `reject` or `auto`) and `reason`; the summary counts it. (The staff decision flow itself arrives with G8 in Feature 3.)
- L7-a: Given a log with every event kind, when the summary is made, then it returns exactly `messages_in`, `messages_out`, `tool_calls`, `tool_errors` (tool calls with `ok` false), `blocked` (`guardrail_blocked` + `prompt_leak_blocked`), `refunds_approved` (`approval` of `issue_refund` with decision `approve` or `auto`), `refunds_rejected`, `errors` (lines with level `ERROR`). Given no log file, then all eight are zero.
- L8-a: Given the log file, when staff run the summary command, then the eight counts are printed; when they run the last-lines command with 20, then the last 20 lines are printed in an easy-to-read form, one event per line. Given no log file, then a polite empty message is printed.

## 5. Edge cases
- Blank input in the chat is ignored without calling the model; `new` and `exit` work in any capitals.
- An agent run that ends without text (for example only tool calls) shows a short polite fallback, never an empty reply.
- Tool calls and the final reply in the same run: tool steps appear first, the reply last; the reply is never printed word by word while the model writes.
- A broken tool is recorded twice on purpose: `tool_call` with `ok` false (L5) and an `error` line with `where` naming the tool (L3).
- Masking happens before cutting to 500/200 characters, so a phone number straddling the cut cannot leak half-masked.
- A log line outside a chat (for example the startup model check) has no `thread_id` key rather than a null.
- A mixed dict/list inside tool arguments still has personal data masked.
- Two agents built without a shared checkpointer keep separate chats; one agent with one checkpointer keeps chats apart by thread ID.
- A missing or unreadable log line (blank or broken JSON) is skipped by the summary, never a crash.
- `logs --last` with a missing or non-positive number is refused with a clear message.
- `REQUESTS_PER_MINUTE` missing in the environment falls back to 6; a value that is not a positive whole number stops with a clear error naming the setting.
- A missing `.env` key when running the startup check prints the clear error and exits non-zero, no traceback.
- Two stores (or two agents) never share tickets, refunds or chat history.

## 6. Not included
- Guardrails G1–G9 (input blocking, 3 strikes, leak check, PII middleware, refund approval, call limits) and evals G11–G12 — Feature 3.
- Ticket triage bonus (R19–R23).
- Saving chats, tickets or refunds after the program closes.
- A web or graphical interface — terminal only.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| (none — CLIENT-BRIEF.md and TECH-REQUIREMENTS.md answer every rule above) | |

## 8. Change log
- v1 (2026-12-18): first version, written from CLIENT-BRIEF.md Feature 2 (R24–R29, L1–L8) and TECH-REQUIREMENTS.md S4–S6, sections 4–6.
