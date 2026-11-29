
import uuid
import gradio as gr

from agent import agent
from langgraph.types import Command


# --------------------------------------------------
# 1. Helper functions
# --------------------------------------------------

def extract_response(response):
    """Extract readable text from the agent's final message."""

    content = response["messages"][-1].content

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        text_parts = [
            item["text"]
            for item in content
            if isinstance(item, dict)
            and item.get("type") == "text"
        ]
        return "\n".join(text_parts)

    return str(content)


def add_message(history, role, content):
    """Add a message to Gradio chatbot history."""

    history = list(history or [])

    history.append({
        "role": role,
        "content": content
    })

    return history


# --------------------------------------------------
# 2. Handle user messages
# --------------------------------------------------

def respond(message, history, thread_id, pending_action):

    if not message.strip():
        return history, "", pending_action, "Please enter a message.", "", "", ""

    # Don't accept another request while approval is pending.
    if pending_action:
        return (
            history,
            "",
            pending_action,
            "Please approve, edit, or reject the pending email first.",
            "",
            "",
            ""
        )

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    try:
        response = agent.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": message
                    }
                ]
            },
            config=config
        )

        history = add_message(history, "user", message)

        # Check for a Human-in-the-Loop interrupt.
        if response.get("__interrupt__"):

            interrupt = response["__interrupt__"][0]

            interrupt_data = interrupt.value

            action = interrupt_data["action_requests"][0]

            original_args = action["args"]

            pending_action = interrupt_data

            approval_message = (
                "### Human approval required\n\n"
                "The assistant wants to send an email. "
                "Review the proposed email below."
            )

            history = add_message(
                history,
                "assistant",
                "An email action is waiting for your approval."
            )

            return (
                history,
                "",
                pending_action,
                approval_message,
                original_args.get("to", ""),
                original_args.get("subject", ""),
                original_args.get("body", "")
            )

        assistant_response = extract_response(response)

        history = add_message(
            history,
            "assistant",
            assistant_response
        )

        return history, "", None, "No pending approval.", "", "", ""

    except Exception as error:

            user_message = handle_error(
                error,
                "Gradio"
            )

            history = add_message(
                history,
                "assistant",
                user_message
            )

            return (
                history,
                "",
                pending_action,
                "An error occurred. Please try again.",
                "",
                "",
                ""
            )


# --------------------------------------------------
# 3. Resume the interrupted agent
# --------------------------------------------------
def handle_error(error, context):
    """
    Log technical error details for developers
    and return a safe message for the UI.
    """

    print(
        f"\n[{context} Error] "
        f"{type(error).__name__}: {error}"
    )

    return (
        "Something went wrong while processing your request. "
        "Please try again. If the problem continues, contact support."
    )


def resume_agent(
    decision,
    history,
    thread_id,
    pending_action,
    edited_to="",
    edited_subject="",
    edited_body=""
):

    if not pending_action:
        return (
            history,
            None,
            "There is no pending email action.",
            "",
            "",
            ""
        )

    action = pending_action["action_requests"][0]

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    if decision == "approve":

        human_decision = {
            "type": "approve"
        }

    elif decision == "reject":

        human_decision = {
            "type": "reject",
            "message": "Rejected by human reviewer."
        }

    elif decision == "edit":

        if "@" not in edited_to or "." not in edited_to:
            return (
                history,
                pending_action,
                "Please enter a valid recipient email address.",
                edited_to,
                edited_subject,
                edited_body
            )

        if not edited_subject.strip() or not edited_body.strip():
            return (
                history,
                pending_action,
                "Subject and body cannot be empty.",
                edited_to,
                edited_subject,
                edited_body
            )

        human_decision = {
            "type": "edit",
            "edited_action": {
                "name": action["name"],
                "args": {
                    "to": edited_to,
                    "subject": edited_subject,
                    "body": edited_body
                }
            }
        }

    else:
        return (
            history,
            pending_action,
            "Unknown decision.",
            edited_to,
            edited_subject,
            edited_body
        )

    try:
        response = agent.invoke(
            Command(
                resume={
                    "decisions": [human_decision]
                }
            ),
            config=config
        )

        final_response = extract_response(response)

        history = add_message(
            history,
            "assistant",
            final_response
        )

        return (
            history,
            None,
            "Decision processed successfully.",
            "",
            "",
            ""
        )

    except Exception as error:

        user_message = handle_error(
            error,
            "HITL"
        )

        return (
            history,
            pending_action,
            user_message,
            edited_to,
            edited_subject,
            edited_body
        )

# --------------------------------------------------
# 4. Gradio interface
# --------------------------------------------------

with gr.Blocks(title="Bank Email Assistant") as demo:

    gr.Markdown(
        """
        # Bank Email Assistant

        ### AI-powered email assistant with security guardrails

        Search emails, summarize information, draft replies,
        and review email actions before execution.
        """
    )

    # Conversation and pending-action state.
    session_id = gr.State(
        value=lambda: str(uuid.uuid4())
    )

    pending_action = gr.State(value=None)

    chatbot = gr.Chatbot(
        height=450,
        placeholder="Start a conversation with your email assistant."
    )

    with gr.Row():

        message = gr.Textbox(
            placeholder="Ask me to search emails or draft a reply...",
            show_label=False,
            scale=8
        )

        send_button = gr.Button(
            "Send",
            variant="primary",
            scale=1
        )

    gr.Markdown("---")

    # Human approval section.
    gr.Markdown("## Human Approval")

    approval_info = gr.Markdown(
        "No pending approval."
    )

    with gr.Group():

        recipient = gr.Textbox(
            label="Recipient",
            placeholder="recipient@example.com"
        )

        subject = gr.Textbox(
            label="Subject"
        )

        body = gr.Textbox(
            label="Email Body",
            lines=5
        )

        with gr.Row():

            approve_button = gr.Button(
                "Approve",
                variant="primary"
            )

            edit_button = gr.Button(
                "Save Edited Email",
                variant="secondary"
            )

            reject_button = gr.Button(
                "Reject",
                variant="stop"
            )

    # --------------------------------------------------
    # 5. Event handlers
    # --------------------------------------------------

    chat_inputs = [
        message,
        chatbot,
        session_id,
        pending_action
    ]

    chat_outputs = [
        chatbot,
        message,
        pending_action,
        approval_info,
        recipient,
        subject,
        body
    ]

    message.submit(
        respond,
        inputs=chat_inputs,
        outputs=chat_outputs
    )

    send_button.click(
        respond,
        inputs=chat_inputs,
        outputs=chat_outputs
    )

    # Approve original email.
    approve_button.click(
        lambda history, thread_id, pending:
            resume_agent(
                "approve",
                history,
                thread_id,
                pending
            ),
        inputs=[
            chatbot,
            session_id,
            pending_action
        ],
        outputs=[
            chatbot,
            pending_action,
            approval_info,
            recipient,
            subject,
            body
        ]
    )

    # Edit and approve email.
    edit_button.click(
        lambda history, thread_id, pending, to, subject, body:
            resume_agent(
                "edit",
                history,
                thread_id,
                pending,
                to,
                subject,
                body
            ),
        inputs=[
            chatbot,
            session_id,
            pending_action,
            recipient,
            subject,
            body
        ],
        outputs=[
            chatbot,
            pending_action,
            approval_info,
            recipient,
            subject,
            body
        ]
    )

    # Reject email.
    reject_button.click(
        lambda history, thread_id, pending:
            resume_agent(
                "reject",
                history,
                thread_id,
                pending
            ),
        inputs=[
            chatbot,
            session_id,
            pending_action
        ],
        outputs=[
            chatbot,
            pending_action,
            approval_info,
            recipient,
            subject,
            body
        ]
    )


# --------------------------------------------------
# 6. Launch application
# --------------------------------------------------

if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860
    )
