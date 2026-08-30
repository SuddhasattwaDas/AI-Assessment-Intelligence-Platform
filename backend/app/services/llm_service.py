import os
import json
import re

from groq import Groq


class LLMService:

    def __init__(self):
        self.api_key = os.getenv("GROQ_API_KEY")

        self.model = os.getenv(
            "GROQ_MODEL",
            "openai/gpt-oss-120b"
        )

        self.client = None

        if self.api_key:
            self.client = Groq(
                api_key=self.api_key
            )

    def is_configured(self) -> bool:
        return self.client is not None

    def _extract_json(self, content: str):
        """
        Extract JSON safely even if the LLM wraps it
        inside markdown code blocks.
        """

        if not content:
            raise ValueError("LLM returned an empty response")

        content = content.strip()

        # Remove markdown JSON blocks
        content = re.sub(
            r"^```json\s*",
            "",
            content,
            flags=re.IGNORECASE
        )

        content = re.sub(
            r"^```\s*",
            "",
            content
        )

        content = re.sub(
            r"\s*```$",
            "",
            content
        )

        content = content.strip()

        # Direct JSON
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass

        # Try extracting JSON object
        object_match = re.search(
            r"\{.*\}",
            content,
            re.DOTALL
        )

        if object_match:
            return json.loads(
                object_match.group()
            )

        raise ValueError(
            f"Could not parse JSON from LLM response:\n{content}"
        )

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        max_tokens: int = 8000
    ):

        if not self.client:
            raise ValueError(
                "GROQ_API_KEY is not configured. "
                "Check your .env file and restart Uvicorn."
            )

        response = self.client.chat.completions.create(
            model=self.model,

            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],

            temperature=temperature,

            max_completion_tokens=max_tokens
        )

        content = response.choices[0].message.content

        return self._extract_json(content)


llm_service = LLMService()