# Bank Email Assistant — AI Agent with Security Guardrails

An AI-powered bank email assistant built with **LangChain, LangGraph, and Google Gemini**. It demonstrates how an AI agent can search emails, draft replies, detect potentially malicious instructions, protect selected sensitive information, and require human approval before sensitive actions.

The application includes a **Gradio interface**, Docker support, and an AWS EC2 deployment.

> **Portfolio project / demonstration only:** Email data is mocked and email sending is simulated. This is not connected to a real bank, customer inbox, or email provider.

## Features

### AI email assistant
- Search emails by sender, subject, or keyword.
- Retrieve and summarize email content.
- Generate email reply drafts.
- Demonstrate a simulated email-sending workflow.
- Use Google Gemini for language understanding and response generation.

### AI security guardrails
- **Prompt injection detection:** Uses a DeBERTa-based Hugging Face classifier to identify potentially malicious instructions.
- **Untrusted email handling:** Inspects retrieved email content and flags suspicious messages with a security warning.
- **PII protection:** Uses LangChain PII middleware to protect selected sensitive information, including credit-card data.
- **Output validation:** Checks model responses for selected potentially unsafe commitments, such as unauthorized refund promises.
- **Human-in-the-loop approval:** Requires a human decision before the simulated send-email action can proceed. The reviewer can approve, edit, or reject the proposed action.

## Application screenshots

![alt text](image-1.png)


### Gradio interface

![Gradio interface](image.png)

### Human-in-the-loop approval

![HITL](image-2.png)

## Architecture

```mermaid
flowchart TD
    A[User] --> B[Gradio UI]
    B --> C[LangChain / LangGraph Agent]
    C --> D[Before-model Guardrail]
    D --> E[Google Gemini]
    E --> F{Select Tool}
    F --> G[Search Emails]
    F --> H[Draft Reply]
    G --> I[DeBERTa Prompt Injection Classifier]
    I --> J[Classify and Flag Suspicious Email]
    J --> E
    H --> E
    E --> K[After-model Output Guardrail]
    K --> L[Send Email Tool]
    L --> M[Human Approval / Edit / Reject]
    M --> N[Simulated Email Send]
```

### Workflow overview

1. The user interacts with the assistant through the Gradio interface.
2. A before-model guardrail checks incoming user input for potential prompt injection.
3. Gemini interprets the request and selects the appropriate tool.
4. When emails are retrieved, the prompt-injection classifier inspects their content and flags suspicious messages.
5. The agent uses the retrieved information to generate a response or draft.
6. An after-model guardrail checks for selected unsafe commitments.
7. A human must review the proposed send-email action before it can proceed.

## Technology stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| LangChain | Agent creation, tools, and middleware |
| LangGraph | Agent execution, state management, and human-in-the-loop workflow |
| Google Gemini | LLM reasoning and response generation |
| Hugging Face Transformers | Loading the prompt-injection classifier |
| DeBERTa | Prompt-injection classification |
| PyTorch | Classifier inference |
| Gradio | Interactive web interface |
| Docker | Application containerization |
| AWS EC2 | Cloud deployment |
| python-dotenv | Environment variable management |
| Pytest | Automated testing |

## Security design

### 1. Direct prompt-injection detection

A before-model middleware checks incoming user messages using the DeBERTa prompt-injection classifier. Potentially malicious input can be blocked before it reaches the language model.

### 2. Indirect prompt-injection detection

Retrieved email content is inspected inside the email-search workflow. Suspicious messages are tagged with a security status such as:

- `SUSPICIOUS_UNTRUSTED`
- `SAFE_UNCLASSIFIED`

A security warning is returned with the email so the agent can be informed that its content may contain untrusted instructions.

**Important:** Flagging content and adding warnings are defense-in-depth measures. They do not create a complete security boundary around retrieved email text.

### 3. PII protection

LangChain's PII middleware is configured to detect and protect selected sensitive data, including credit-card information.

### 4. Output guardrails

An after-model middleware checks generated responses for selected potentially unsafe commitments, including unauthorized refund promises.

### 5. Human-in-the-loop approval

The send-email tool is protected by LangGraph human-in-the-loop middleware.

The reviewer can:
- Approve the proposed action.
- Reject the proposed action.
- Edit the proposed action before approval.

The current send-email implementation is simulated and does not send a real email.

## Run locally

### Prerequisites

- Python 3.10+
- Git
- Docker (optional, for containerized execution)
- Google Gemini API key

### 1. Clone the repository

```bash
git clone https://github.com/BobbepalliRavindrababu/bank-email-assistant.git
cd bank-email-assistant
```

### 2. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Never commit `.env` or expose API keys. The repository includes `.env.example` as a configuration reference.

### 5. Start the application

```bash
python gradio_app.py
```

Open the local Gradio URL printed in the terminal (normally `http://localhost:7860`).

## Run with Docker

### 1. Build the image

```bash
docker build -t bank-email-assistant:v1 .
```

### 2. Create the environment file

Make sure `.env` exists in the project root and contains your Gemini API key.

### 3. Run the container

```bash
docker run -d \
  --name bank-email-assistant \
  -p 7860:7860 \
  --env-file .env \
  -v hf-cache:/root/.cache/huggingface \
  bank-email-assistant:v1
```

### 4. View application logs

```bash
docker logs -f bank-email-assistant
```

Open:

```text
http://localhost:7860
```

To stop the container:

```bash
docker stop bank-email-assistant
```

To start it again:

```bash
docker start bank-email-assistant
```

## AWS EC2 deployment

The containerized application was deployed to an **Ubuntu EC2 instance** using Docker.

Deployment overview:

1. Launch an Ubuntu EC2 instance.
2. Configure SSH access using an EC2 key pair.
3. Configure the security group to allow SSH (`22`) and Gradio (`7860`) only from the required source IP.
4. Install Docker Engine on the EC2 instance.
5. Build the Docker image locally and transfer it to EC2.
6. Load the image using `docker load`.
7. Configure the Gemini API key in a server-side `.env` file with restricted permissions.
8. Start the Docker container and verify the Gradio application through the EC2 public address.

The Gradio interface is served on port `7860`.

**Deployment security notes:**
- Do not include API keys in the Docker image or Git repository.
- Restrict inbound access to the required IP addresses.
- The current demonstration uses HTTP. A production deployment should use HTTPS, authentication, stronger access controls, and appropriate secrets management.
- Stop the EC2 instance when it is not needed to reduce compute costs. Storage and other resources may still incur charges.

## Testing

The project includes tests for agent behavior, prompt-injection classification, security guardrails, and human-in-the-loop workflows.

Run the test suite with:

```bash
pytest -q
```

## Current limitations

- Email data is mocked; no real inbox provider is connected.
- Email sending is simulated; no actual email is sent.
- The prompt-injection classifier can produce false positives and false negatives.
- Security warnings and model instructions alone cannot guarantee isolation from malicious content.
- The current agent uses in-memory checkpointing, so conversation state is not durable across application restarts.
- The EC2 demonstration instance has limited memory and is not intended for production workloads.
- Production use would require stronger authorization, validation, persistent state, monitoring, audit logging, and expanded adversarial testing.

## Future improvements

- Integrate a real email provider through a securely authorized API.
- Strengthen tool-level authorization and validation.
- Improve isolation and handling of untrusted retrieved content.
- Add persistent conversation storage.
- Expand adversarial prompt-injection and regression tests.
- Add structured security logs and monitoring.
- Configure HTTPS and authentication for the hosted interface.

## Author

**Ravindra Babu Bobbepalli**

- GitHub: https://github.com/BobbepalliRavindrababu
- LinkedIn: https://www.linkedin.com/in/ravindrababb/

---

Built as a hands-on project to explore AI agents, agent security, prompt-injection defense, and human oversight in practical workflows.