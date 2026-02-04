from groq import Groq

from config import settings


class LLMService:
    def __init__(self):
        self.client = Groq(api_key=settings.GROQ_API_KEY)

    def get_completion(
        self, messages: list[dict], tools: list[dict] | None = None
    ) -> dict:
        """Get LLM completion, returns standardized dict."""
        kwargs = {"model": settings.MODEL_NAME, "messages": messages}
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        msg = self.client.chat.completions.create(**kwargs).choices[0].message

        result = {"role": msg.role, "content": msg.content}
        if msg.tool_calls:
            result["tool_calls"] = [
                {
                    "id": tc.id,
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                }
                for tc in msg.tool_calls
            ]
        return result
