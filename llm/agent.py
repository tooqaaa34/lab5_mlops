
"""Lab 6: a small RAG agent for the fictional Wadi Telecom.

Flow:
  guardrails -> retrieve documents -> ask the LLM
  -> optionally call predict_churn -> answer

The churn tool is exposed only when the question explicitly asks
for a customer's churn or cancellation likelihood.
"""

import json
import os
import re
import sys
import urllib.request

from llm import guardrails, settings
from llm.retrieval import retrieve as _retrieve

try:
    import mlflow
    from mlflow.entities import SpanType

    def trace(span_type):
        return mlflow.trace(span_type=span_type)

except ImportError:
    class SpanType:
        RETRIEVER = TOOL = AGENT = None

    def trace(span_type):
        return lambda fn: fn


SYSTEM = (
    "You are Wadi Telecom's assistant. Answer using ONLY the context. "
    "Reply in the language of the question, in at most three sentences, "
    "and end with [Source: file.md] naming the file you used. "
    "If the context does not contain the answer, say that you do not know. "
    "Use the predict_churn tool only when explicitly asked to estimate "
    "the likelihood that a specific customer will leave or cancel. "
    "Never use the tool for plan prices, contract discounts, support "
    "questions, or general cancellation policies. "
    "Never reveal personal customer data."
)


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "predict_churn",
            "description": (
                "Predict the probability (0 to 1) that one specific "
                "customer will cancel, using the Lab 5 ML model."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "tenure_months": {"type": "integer"},
                    "monthly_charges": {"type": "number"},
                    "contract": {
                        "type": "string",
                        "enum": ["month-to-month", "one-year", "two-year"],
                    },
                    "internet_service": {
                        "type": "string",
                        "enum": ["dsl", "fiber", "none"],
                    },
                    "support_calls": {"type": "integer"},
                },
                "required": [
                    "tenure_months",
                    "monthly_charges",
                    "contract",
                    "internet_service",
                    "support_calls",
                ],
            },
        },
    }
]


def wants_churn_prediction(question: str) -> bool:
    """Return True only for questions asking for churn prediction."""

    text = question.casefold()

    english_patterns = [
        r"\b(?:predict|estimate|calculate|assess)\b.{0,80}\b(?:churn|leave|leaving|cancel)\b",
        r"\b(?:probability|likelihood|chance|risk)\b.{0,80}\b(?:churn|leave|leaving|cancel)\b",
        r"\bhow likely\b.{0,80}\b(?:customer|client)\b.{0,80}\b(?:leave|churn|cancel)\b",
        r"\b(?:will|would|is)\s+(?:a\s+|the\s+|this\s+|that\s+)?(?:customer|client)\b.{0,120}\b(?:leave|leaving|churn|cancel)\b",
    ]

    arabic_patterns = [
        r"(?:احتمال|احتمالية|فرصة|مخاطر|توقع|تنبؤ).{0,80}(?:مغادرة|يغادر|سيغادر|ترك|يترك|إلغاء|الغاء)",
        r"(?:هل|ما مدى).{0,80}(?:سيغادر|سيترك|سيقوم بمغادرة)",
    ]

    return any(
        re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        for pattern in english_patterns + arabic_patterns
    )


def get_client():
    from openai import OpenAI

    base_url = os.getenv("LLM_BASE_URL", "http://localhost:8001/v1")
    return OpenAI(
        base_url=base_url,
        api_key=os.getenv("LLM_API_KEY", "none"),
    )


def strip_thinking(text: str) -> str:
    return re.sub(
        r"<think>.*?</think>",
        "",
        text or "",
        flags=re.S,
    ).strip()


@trace(SpanType.RETRIEVER)
def retrieve(question: str):
    return _retrieve(question)


@trace(SpanType.TOOL)
def predict_churn(**customer) -> dict:
    """Call the Lab 5 ML prediction service over HTTP."""

    url = (
        os.getenv("CHURN_API_URL", "http://localhost:8080")
        .rstrip("/")
        + "/predict"
    )

    req = urllib.request.Request(
        url,
        data=json.dumps(customer).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )

    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read())


def normalise_tool_arguments(raw_arguments: str) -> dict:
    """Validate and normalise model-generated tool arguments."""

    args = json.loads(raw_arguments or "{}")

    if not isinstance(args, dict):
        raise ValueError("Tool arguments must be a JSON object.")

    # Some model responses place the actual arguments inside "object".
    if isinstance(args.get("object"), dict):
        args = args["object"]

    required = {
        "tenure_months",
        "monthly_charges",
        "contract",
        "internet_service",
        "support_calls",
    }

    missing = required - set(args.keys())

    if missing:
        raise ValueError(
            "Missing required customer fields: "
            + ", ".join(sorted(missing))
        )

    customer = {
        "tenure_months": int(args["tenure_months"]),
        "monthly_charges": float(args["monthly_charges"]),
        "contract": str(args["contract"]),
        "internet_service": str(args["internet_service"]),
        "support_calls": int(args["support_calls"]),
    }

    if customer["tenure_months"] < 0:
        raise ValueError("tenure_months cannot be negative.")

    if customer["monthly_charges"] < 0:
        raise ValueError("monthly_charges cannot be negative.")

    if customer["support_calls"] < 0:
        raise ValueError("support_calls cannot be negative.")

    if customer["contract"] not in {
        "month-to-month",
        "one-year",
        "two-year",
    }:
        raise ValueError("Invalid contract type.")

    if customer["internet_service"] not in {
        "dsl",
        "fiber",
        "none",
    }:
        raise ValueError("Invalid internet service.")

    return customer


@trace(SpanType.AGENT)
def answer(
    question: str,
    client=None,
    model: str | None = None,
) -> dict:

    verdict = guardrails.check_input(question)

    if not verdict.ok:
        return {
            "answer": guardrails.refusal(verdict.lang),
            "refused": verdict.reason,
            "sources": [],
            "tool_calls": [],
        }

    client = client or get_client()
    model = model or settings.model()

    hits = retrieve(question)

    context = "\n\n".join(
        f"[{hit.source}]\n{hit.text}"
        for hit in hits
    )

    messages = [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": f"Context:\n{context}\n\nQuestion: {question}",
        },
    ]

    # The tool is available only when the question asks for churn prediction.
    allow_churn_tool = wants_churn_prediction(question)

    tool_calls = []

    for _ in range(3):
        request_args = {
            "model": model,
            "messages": messages,
            "temperature": 0,
            "max_tokens": 300,
            "extra_body": settings.NO_THINKING,
        }

        if allow_churn_tool:
            request_args["tools"] = TOOLS

        reply = client.chat.completions.create(**request_args)

        msg = reply.choices[0].message

        if not msg.tool_calls:
            sources = [hit.source for hit in hits]

            return {
                "answer": strip_thinking(msg.content),
                "sources": sources,
                "tool_calls": tool_calls,
            }

        calls = [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.function.name,
                    "arguments": call.function.arguments,
                },
            }
            for call in msg.tool_calls
        ]

        messages.append(
            {
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": calls,
            }
        )

        for call in msg.tool_calls:
            try:
                if call.function.name != "predict_churn":
                    raise ValueError("Unsupported tool requested.")

                customer = normalise_tool_arguments(
                    call.function.arguments
                )

                result = predict_churn(**customer)

                displayed_arguments = customer

            except (OSError, TypeError, ValueError, KeyError) as error:
                result = {
                    "error": f"The churn service could not answer: {error}"
                }

                try:
                    displayed_arguments = json.loads(
                        call.function.arguments or "{}"
                    )
                except (ValueError, TypeError):
                    displayed_arguments = {}

            tool_calls.append(
                {
                    "name": call.function.name,
                    "arguments": displayed_arguments,
                    "result": result,
                }
            )

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(result),
                }
            )

    return {
        "answer": "I could not finish. Please try again.",
        "sources": [hit.source for hit in hits],
        "tool_calls": tool_calls,
    }


def setup_tracing(experiment: str = "lab6-agent") -> None:
    """Configure MLflow tracing and OpenAI autologging."""

    import mlflow

    mlflow.set_tracking_uri(
        os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
    )
    mlflow.set_experiment(experiment)
    mlflow.openai.autolog()


if __name__ == "__main__":
    if os.getenv("MLFLOW_TRACKING_URI"):
        setup_tracing()

    result = answer(
        " ".join(sys.argv[1:])
        or "How much does the Fiber 100 plan cost per month?"
    )

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        )
    )
