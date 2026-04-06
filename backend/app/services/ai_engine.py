import litellm
import json
import os
import logging
from sqlalchemy.orm import Session
from app.models.models import ModelStat, BotConfig

logger = logging.getLogger(__name__)

class AIEngine:
    def __init__(self, db: Session):
        self.db = db
        # Dynamically set API keys from DB to environment so litellm can pick them up
        keys_to_set = [
            ("openai_api_key", "OPENAI_API_KEY"),
            ("anthropic_api_key", "ANTHROPIC_API_KEY"),
            ("gemini_api_key", "GEMINI_API_KEY"),
            ("groq_api_key", "GROQ_API_KEY")
        ]

        for db_key, env_var in keys_to_set:
            conf = self.db.query(BotConfig).filter(BotConfig.key == db_key).first()
            if conf and conf.value:
                os.environ[env_var] = str(conf.value)

    def _track_cost(self, response, task_type: str):
        try:
            model = response.get("model", "unknown")
            usage = response.get("usage", {})
            tokens = usage.get("total_tokens", 0)

            # LiteLLM cost calculation
            cost = litellm.completion_cost(completion_response=response)

            stat = ModelStat(
                model_name=model,
                task_type=task_type,
                tokens_used=tokens,
                cost_usd=cost
            )
            self.db.add(stat)
            self.db.commit()

            return {"model": model, "cost": cost, "tokens": tokens}
        except Exception as e:
            logger.error(f"Failed to track cost: {e}")
            return {"model": "unknown", "cost": 0.0, "tokens": 0}

    def analyze_code_health(self, code_content: str, model: str = "gpt-4o-mini") -> dict:
        prompt = f"""
        Analyze the following code for health and quality.
        Return a JSON object with:
        1. "score_percent": an integer from 0 to 100 representing overall quality.
        2. "issues": a list of string descriptions of minor issues or bad practices.

        Code:
        ```
        {code_content[:15000]}
        ```
        """
        try:
            response = litellm.completion(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                response_format={ "type": "json_object" }
            )
            stats = self._track_cost(response, "health_analysis")
            content = response.choices[0].message.content
            return {
                "result": json.loads(content),
                "stats": stats
            }
        except Exception as e:
            logger.error(f"Error in analyze_code_health: {e}")
            return {"result": {"score_percent": 50, "issues": ["Analysis failed"]}, "stats": {}}

    def find_vulnerabilities(self, code_content: str, model: str = "gpt-4o-mini") -> dict:
        prompt = f"""
        Analyze the following code for SECURITY vulnerabilities.
        Return a JSON object with a key "vulnerabilities" containing a list of objects.
        Each object should have:
        - "severity": "critical", "high", "medium", or "low"
        - "description": clear explanation of the vulnerability
        - "line_number": approximate line number if known (integer)

        If no vulnerabilities are found, return {{"vulnerabilities": []}}.

        Code:
        ```
        {code_content[:15000]}
        ```
        """
        try:
            response = litellm.completion(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                response_format={ "type": "json_object" }
            )
            stats = self._track_cost(response, "find")
            content = response.choices[0].message.content
            return {
                "result": json.loads(content),
                "stats": stats
            }
        except Exception as e:
            logger.error(f"Error in find_vulnerabilities: {e}")
            return {"result": {"vulnerabilities": []}, "stats": {}}

    def verify_vulnerability(self, code_content: str, vulnerability_description: str, model: str = "gpt-4o-mini") -> dict:
        prompt = f"""
        Another agent flagged the following vulnerability in the code:
        "{vulnerability_description}"

        Code:
        ```
        {code_content[:15000]}
        ```

        Verify if this is a real vulnerability (True/False).
        Return a JSON object: {{"is_real": boolean, "reason": "explanation"}}
        """
        try:
            response = litellm.completion(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                response_format={ "type": "json_object" }
            )
            stats = self._track_cost(response, "verify")
            content = response.choices[0].message.content
            return {
                "result": json.loads(content),
                "stats": stats
            }
        except Exception as e:
            logger.error(f"Error in verify_vulnerability: {e}")
            return {"result": {"is_real": False, "reason": "Analysis failed"}, "stats": {}}

    def fix_vulnerability(self, code_content: str, vulnerability_description: str, model: str = "gpt-4o") -> dict:
        prompt = f"""
        Fix the following vulnerability in the code:
        "{vulnerability_description}"

        Return ONLY the fixed code without any markdown formatting or explanation. Ensure the entire file is returned correctly, applying only the necessary fix.

        Code:
        ```
        {code_content[:15000]}
        ```
        """
        try:
            response = litellm.completion(
                model=model,
                messages=[{"role": "user", "content": prompt}]
            )
            stats = self._track_cost(response, "fix")
            content = response.choices[0].message.content
            if content.startswith("```"):
                content = "\n".join(content.split("\n")[1:])
            if content.endswith("```"):
                content = "\n".join(content.split("\n")[:-1])
            return {
                "fixed_code": content.strip(),
                "stats": stats
            }
        except Exception as e:
            logger.error(f"Error in fix_vulnerability: {e}")
            return {"fixed_code": code_content, "stats": {}}
