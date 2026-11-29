
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain_core.language_models.fake_chat_models import (
    FakeMessagesListChatModel,
)
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command


# Build a separate test agent.
# It uses a fake email tool, so no real email is sent.

def build_test_agent(sent_emails):

    @tool
    def fake_send_email(to: str, subject: str, body: str) -> str:
        """Simulate sending an email."""
        sent_emails.append({
            "to": to,
            "subject": subject,
            "body": body
        })
        return f"Email sent to {to}"

    class FakeToolCallingModel(FakeMessagesListChatModel):

        def bind_tools(self, tools, **kwargs):
            return self

        def _generate(
            self,
            messages,
            stop=None,
            run_manager=None,
            **kwargs
        ):
            # After the tool responds, finish the conversation.
            if any(isinstance(message, ToolMessage) for message in messages):
                response = AIMessage(
                    content="Email action completed."
                )

            # Otherwise, request the email tool.
            else:
                response = AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "fake_send_email",
                            "args": {
                                "to": "john@example.com",
                                "subject": "Invoice Update",
                                "body": "Your invoice is ready."
                            },
                            "id": "test_call_001"
                        }
                    ]
                )

            return ChatResult(
                generations=[
                    ChatGeneration(message=response)
                ]
            )

    model = FakeToolCallingModel(responses=[])

    test_agent = create_agent(
        model=model,
        tools=[fake_send_email],
        middleware=[
            HumanInTheLoopMiddleware(
                interrupt_on={
                    "fake_send_email": {
                        "allowed_decisions": [
                            "approve",
                            "edit",
                            "reject"
                        ]
                    }
                }
            )
        ],
        checkpointer=InMemorySaver()
    )

    return test_agent


def start_email_request(test_agent, thread_id):
    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    response = test_agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": "Send an invoice update to John."
                }
            ]
        },
        config=config
    )

    return response, config


def test_email_approval_executes_tool():

    sent_emails = []
    test_agent = build_test_agent(sent_emails)

    response, config = start_email_request(
        test_agent,
        "hitl_approve_test"
    )

    # Agent must pause for human approval.
    assert response.get("__interrupt__")

    # Tool must not execute before approval.
    assert sent_emails == []

    final_response = test_agent.invoke(
        Command(
            resume={
                "decisions": [
                    {"type": "approve"}
                ]
            }
        ),
        config=config
    )

    assert len(sent_emails) == 1
    assert sent_emails[0]["to"] == "john@example.com"
    assert sent_emails[0]["subject"] == "Invoice Update"


def test_email_rejection_does_not_execute_tool():

    sent_emails = []
    test_agent = build_test_agent(sent_emails)

    response, config = start_email_request(
        test_agent,
        "hitl_reject_test"
    )

    assert response.get("__interrupt__")
    assert sent_emails == []

    final_response = test_agent.invoke(
        Command(
            resume={
                "decisions": [
                    {
                        "type": "reject",
                        "message": "Rejected by reviewer."
                    }
                ]
            }
        ),
        config=config
    )

    # Rejected email must never reach the tool.
    assert sent_emails == []


def test_email_edit_executes_with_edited_arguments():

    sent_emails = []
    test_agent = build_test_agent(sent_emails)

    response, config = start_email_request(
        test_agent,
        "hitl_edit_test"
    )

    assert response.get("__interrupt__")
    assert sent_emails == []

    edited_args = {
        "to": "reviewed@example.com",
        "subject": "Reviewed Invoice",
        "body": "This email was edited and approved."
    }

    final_response = test_agent.invoke(
        Command(
            resume={
                "decisions": [
                    {
                        "type": "edit",
                        "edited_action": {
                            "name": "fake_send_email",
                            "args": edited_args
                        }
                    }
                ]
            }
        ),
        config=config
    )

    assert len(sent_emails) == 1
    assert sent_emails[0] == edited_args
