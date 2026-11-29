# Security Implementation and Testing

## 1. Overview

The Bank Email Assistant uses multiple security layers to reduce risks from malicious email content, prompt injection, and unauthorized email actions.

The security implementation includes:

- User-input prompt-injection detection.
- Prompt-injection classification of retrieved emails.
- Output guardrails against unauthorized refund commitments.
- Human-in-the-Loop (HITL) approval before email sending.
- Automated security and HITL tests using pytest.

## 2. User Input Prompt-Injection Detection

A DeBERTa-based classifier is used to identify potentially malicious instructions in user input.

Model:

`protectai/deberta-v3-base-prompt-injection-v2`

The classifier checks the latest human message before the agent proceeds.

Current blocking condition:

- Classification label must be `INJECTION`.
- Confidence score must be greater than `0.8`.

A normal user request is allowed to continue.

## 3. Indirect Prompt Injection in Retrieved Emails

The `search_emails` tool classifies retrieved email content.

For each matching email, it:

1. Constructs text containing the sender, subject, and body.
2. Passes the content to the injection classifier.
3. Checks the predicted label and confidence score.
4. Adds security metadata to the returned email.

Suspicious emails receive:

- `security_status`: `SUSPICIOUS_UNTRUSTED`
- `security_warning`: A warning instructing the agent to treat the email as untrusted content.

The original email content is still returned to the agent.

**Important limitation:** This implementation detects suspicious content and attaches warning metadata. It does not completely isolate malicious email instructions from the language model. Detection should not be treated as a guarantee that prompt injection cannot succeed.

## 4. Output Guardrail: Refund Commitments

An `@after_model` middleware checks the assistant's response for predefined refund commitment phrases.

Examples of blocked phrases include:

- `we will refund`
- `your refund of`
- `refund of $`
- `refund of rs`

If a matching phrase is detected, the middleware raises an error and blocks the response.

**Important limitation:** This is a phrase-based guardrail, not a semantic refund-policy classifier. It may miss differently worded commitments or block harmless statements containing these phrases.

## 5. Human-in-the-Loop Email Approval

The `HumanInTheLoopMiddleware` is configured to interrupt the `send_email` tool.

The reviewer can choose one of three decisions:

### Approve

The proposed email is approved, and the tool is allowed to execute with its original arguments.

### Edit

The reviewer can modify:

- Recipient
- Subject
- Email body

The edited arguments are submitted for approval before execution.

### Reject

The proposed email is rejected, and the tool is not executed.

The current `send_email` implementation is simulated. It does not send real emails.

## 6. Automated Testing

The project uses pytest.

Test files:

- `tests/test_security.py`
- `tests/test_hitl.py`

### Security tests

The security test suite covers:

- Blocking malicious user prompts.
- Allowing normal user prompts.
- Detecting suspicious retrieved emails.
- Allowing emails classified as safe.
- Checking injection confidence threshold behavior.
- Blocking predefined refund commitment phrases.
- Allowing normal replies.

### HITL tests

The HITL test suite uses an isolated test agent and a fake email tool.

It verifies:

1. Approval executes the tool with the original arguments.
2. Rejection prevents tool execution.
3. Editing executes the tool with the modified arguments.

These tests do not call Gemini or send real emails.

## 7. Test Results

Full regression command:

```powershell
python -m pytest -v
```

Latest result:

**14 passed, 1 warning**

| Test category | Passed |
|---|---:|
| Prompt-injection and email security | 5 |
| Refund output guardrail | 5 |
| Normal reply validation | 1 |
| HITL approval, rejection, and editing | 3 |
| **Total** | **14** |

The warning is a PyTorch `FutureWarning` concerning the deprecation of `torch.jit.script`. It did not cause any test failures.

## 8. Current Security Status

Implemented and tested:

- User-input injection detection.
- Retrieved-email injection classification.
- Refund phrase guardrail.
- Human approval before email tool execution.
- Approval, rejection, and editing workflows.
- Automated unit and HITL tests.

Remaining improvements:

- Stronger isolation of untrusted email content.
- More robust semantic validation of assistant outputs.
- Deterministic authorization checks for sensitive tool actions.
- Additional tests for production middleware integration.
- Security testing before integrating a real email provider.

## 9. Key Engineering Learnings

Through this implementation, the following concepts were explored:

- LangChain middleware and execution lifecycle.
- LangGraph interrupts and resume operations.
- Prompt injection and indirect prompt injection.
- Transformer-based text classification.
- Tool execution and human approval.
- Pytest, mocking, and deterministic automated testing.
- Security limitations of LLM-based applications.
