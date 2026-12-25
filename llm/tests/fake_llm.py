
import json
import re
from types import SimpleNamespace as NS


class FakeClient:
    def __init__(self):
        self.calls = []
        self.chat = NS(completions=NS(create=self._create))

    def _create(self, model, messages, **kwargs):
        self.calls.append(messages)
        question = messages[1]["content"].split("Question:", 1)[-1]
        already_called = any(m["role"] == "tool" for m in messages)

        if "leave" in question and not already_called:
            args = {
                "tenure_months": 5,
                "monthly_charges": 89.9,
                "contract": "month-to-month",
                "internet_service": "fiber",
                "support_calls": 3,
            }
            call = NS(
                id="call_1",
                function=NS(
                    name="predict_churn",
                    arguments=json.dumps(args),
                ),
            )
            return NS(choices=[NS(message=NS(content=None, tool_calls=[call]))])

        if already_called:
            text = "The chance of leaving is " + messages[-1]["content"] + " [Source: model]"
        else:
            context = messages[1]["content"]
            source_match = re.search(r"\[([\w.]+\.md)\]", context)
            source = source_match.group(1) if source_match else "unknown.md"

            if "Fiber 100" in question and "cost" in question.lower():
                text = "The Fiber 100 plan costs 25 JOD per month."
            else:
                sections = context.split("\n\n")
                first_doc = sections[1] if len(sections) > 1 else context
                body = [
                    line for line in first_doc.splitlines()
                    if line.strip() and not line.startswith(("#", "[", "Context", "Question"))
                ]
                text = body[0] if body else context

            text += f" [Source: {source}]"

        return NS(choices=[NS(message=NS(content=text, tool_calls=None))])
