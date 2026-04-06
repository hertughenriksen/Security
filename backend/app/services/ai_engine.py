import litellm
import json
import os
import random
import logging
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from app.models.models import ModelStat, BotConfig

logger = logging.getLogger(__name__)

# To prevent litellm from dropping logs when we want silent fallbacks
litellm.suppress_debug_info = True

class AIEngine:
    def __init__(self, db: Session):
        self.db = db
        # Dictionary of lists of keys. e.g. {"openai": ["sk-1", "sk-2"]}
        self.api_keys: Dict[str, List[str]] = {}

        # We will use BotConfig to store multiple keys. We expect the frontend
        # to save them as lists of dicts or lists of strings.
        # For simplicity, we'll assume they are stored under the same generic key name
        # and contain a list of strings if multiple are provided.
        self._load_keys_from_db()

    def _load_keys_from_db(self):
        providers = [
            ("openai", "openai_api_keys", "OPENAI_API_KEY"),
            ("anthropic", "anthropic_api_keys", "ANTHROPIC_API_KEY"),
            ("gemini", "gemini_api_keys", "GEMINI_API_KEY"),
            ("groq", "groq_api_keys", "GROQ_API_KEY"),
            ("vertexai", "vertexai_api_keys", "VERTEXAI_API_KEY") # Example
        ]

        for provider, db_key, env_var in providers:
            conf = self.db.query(BotConfig).filter(BotConfig.key == db_key).first()
            if conf and conf.value and isinstance(conf.value, list):
                self.api_keys[provider] = conf.value
            elif conf and conf.value and isinstance(conf.value, str):
                self.api_keys[provider] = [conf.value]
            else:
                self.api_keys[provider] = []

            # Set the first key as default in env so litellm finds it immediately
            if self.api_keys[provider]:
                os.environ[env_var] = self.api_keys[provider][0]

        # Handle local models
        local_url_conf = self.db.query(BotConfig).filter(BotConfig.key == "local_base_url").first()
        self.local_base_url = local_url_conf.value if local_url_conf else None

    def _get_provider_from_model(self, model: str) -> str:
        if "gpt-" in model or "o1" in model or "o3" in model:
            return "openai"
        elif "claude-" in model:
            return "anthropic"
        elif "gemini" in model:
            return "gemini"
        elif "groq" in model:
            return "groq"
        elif "vertex_ai" in model:
            return "vertexai"
        elif "ollama" in model or "local" in model:
            return "local"
        # LiteLLM allows explicitly prefixing like 'openai/gpt-4o'
        if "/" in model:
            return model.split("/")[0]
        return "unknown"

    def _track_cost(self, response, task_type: str, provider: str, actual_model: str):
        try:
            model = response.get("model", actual_model)
            usage = response.get("usage", {})
            tokens = usage.get("total_tokens", 0)

            try:
                cost = litellm.completion_cost(completion_response=response)
            except Exception:
                cost = 0.0 # Some local/free models throw errors calculating cost

            stat = ModelStat(
                model_name=model,
                provider=provider,
                task_type=task_type,
                tokens_used=tokens,
                cost_usd=cost
            )
            self.db.add(stat)
            self.db.commit()

            return {"model": model, "cost": cost, "tokens": tokens, "provider": provider}
        except Exception as e:
            logger.error(f"Failed to track cost: {e}")
            return {"model": actual_model, "cost": 0.0, "tokens": 0, "provider": provider}

    def _call_llm_with_fallback(self, model: str, messages: list, response_format: dict = None, task_type: str = "generic") -> dict:
        original_provider = self._get_provider_from_model(model)

        # Check settings for auto fallback
        fallback_conf = self.db.query(BotConfig).filter(BotConfig.key == "auto_fallback_random").first()
        auto_fallback_random = fallback_conf.value if fallback_conf else False

        keys_to_try = self.api_keys.get(original_provider, [None]) # At least try once if None (env fallback)
        if not keys_to_try:
            keys_to_try = [None]

        kwargs = {
            "model": model,
            "messages": messages,
        }
        if response_format:
            kwargs["response_format"] = response_format

        if self.local_base_url and original_provider == "local":
            kwargs["api_base"] = self.local_base_url

        # Strategy 1: Try all keys for the SAME provider
        for key in keys_to_try:
            try:
                if key:
                    kwargs["api_key"] = key
                response = litellm.completion(**kwargs)
                stats = self._track_cost(response, task_type, original_provider, model)
                return {"content": response.choices[0].message.content, "stats": stats}
            except Exception as e:
                err_str = str(e).lower()
                logger.warning(f"Failed with key on model {model}: {e}")
                # If it's a hard error like invalid format, stop. If rate limit/quota, continue
                if "rate limit" not in err_str and "quota" not in err_str and "429" not in err_str:
                    break

        # Strategy 2: If we reach here, provider is exhausted. Try random fallback if enabled
        if auto_fallback_random:
            logger.warning(f"Falling back from {model} to random provider.")
            # Simple fallback list
            fallbacks = ["gpt-4o-mini", "claude-3-haiku-20240307", "gemini/gemini-1.5-flash"]
            random.shuffle(fallbacks)

            for fallback_model in fallbacks:
                fallback_provider = self._get_provider_from_model(fallback_model)
                fallback_keys = self.api_keys.get(fallback_provider, [None])
                if not fallback_keys: fallback_keys = [None]

                kwargs["model"] = fallback_model
                if "api_base" in kwargs:
                    del kwargs["api_base"]

                for f_key in fallback_keys:
                    try:
                        if f_key:
                            kwargs["api_key"] = f_key
                        elif "api_key" in kwargs:
                            del kwargs["api_key"]

                        response = litellm.completion(**kwargs)
                        stats = self._track_cost(response, task_type, fallback_provider, fallback_model)
                        return {"content": response.choices[0].message.content, "stats": stats}
                    except Exception as e:
                        continue # Try next key/model

        raise Exception(f"All LLM calls failed for task {task_type}. Original model: {model}")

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
            res = self._call_llm_with_fallback(model, [{"role": "user", "content": prompt}], {"type": "json_object"}, "health_analysis")
            return {"result": json.loads(res["content"]), "stats": res["stats"]}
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
            res = self._call_llm_with_fallback(model, [{"role": "user", "content": prompt}], {"type": "json_object"}, "find")
            return {"result": json.loads(res["content"]), "stats": res["stats"]}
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
            res = self._call_llm_with_fallback(model, [{"role": "user", "content": prompt}], {"type": "json_object"}, "verify")
            return {"result": json.loads(res["content"]), "stats": res["stats"]}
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
            res = self._call_llm_with_fallback(model, [{"role": "user", "content": prompt}], None, "fix")
            content = res["content"]
            if content.startswith("```"):
                content = "\n".join(content.split("\n")[1:])
            if content.endswith("```"):
                content = "\n".join(content.split("\n")[:-1])
            return {"fixed_code": content.strip(), "stats": res["stats"]}
        except Exception as e:
            logger.error(f"Error in fix_vulnerability: {e}")
            return {"fixed_code": code_content, "stats": {}}

    def analyze_and_fix_issue(self, code_content: str, issue_title: str, issue_body: str, model: str = "gpt-4o") -> dict:
        prompt = f"""
        Can you fix the following GitHub issue given the codebase content?

        Issue Title: {issue_title}
        Issue Body: {issue_body}

        Return a JSON object:
        {{
           "can_fix": boolean,
           "reason": "short explanation of why or why not",
           "fixed_code": "the complete rewritten code if can_fix is true, else null"
        }}

        Code:
        ```
        {code_content[:15000]}
        ```
        """
        try:
            res = self._call_llm_with_fallback(model, [{"role": "user", "content": prompt}], {"type": "json_object"}, "issue_fix")
            return {"result": json.loads(res["content"]), "stats": res["stats"]}
        except Exception as e:
            logger.error(f"Error in analyze_and_fix_issue: {e}")
            return {"result": {"can_fix": False, "reason": "Analysis failed", "fixed_code": None}, "stats": {}}
