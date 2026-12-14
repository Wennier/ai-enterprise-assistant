import asyncio
import logging
import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

from .config import Settings, get_settings
from .schemas import ChatMessage

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是企业内部制度与办公流程助手。
回答要求：
1. 只能依据用户提供的资料或已知上下文回答；
2. 如果资料不足，必须明确说明无法确定，不要编造制度、金额、日期或流程；
3. 使用中文，结构清晰，优先给出可执行步骤；
4. 涉及制度、报销、审批、权限等内容时，提醒用户以正式制度和系统记录为准。
"""


class LLMClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._client = None
        self._errors = None

    def _load_openai(self):
        if self._client is not None:
            return self._client, self._errors
        try:
            from openai import (
                APIConnectionError,
                APIStatusError,
                APITimeoutError,
                AsyncOpenAI,
                AuthenticationError,
                RateLimitError,
            )
        except ImportError as exc:
            raise RuntimeError("未安装 openai 依赖，请先执行 pip install -r requirements.txt") from exc

        if not self.settings.llm_api_key:
            raise ValueError("LLM_API_KEY 未配置；可先设置 LLM_MOCK_MODE=true 进行本地联调")
        self._client = AsyncOpenAI(
            api_key=self.settings.llm_api_key,
            base_url=self.settings.llm_base_url,
            timeout=30.0,
        )
        self._errors = {
            "auth": AuthenticationError,
            "rate_limit": RateLimitError,
            "timeout": APITimeoutError,
            "connection": APIConnectionError,
            "status": APIStatusError,
        }
        return self._client, self._errors

    def normalize_messages(self, messages: list[ChatMessage]) -> list[dict[str, str]]:
        normalized = [{"role": "system", "content": SYSTEM_PROMPT}]
        normalized.extend({"role": m.role, "content": m.content} for m in messages)
        return normalized

    async def chat(self, messages: list[ChatMessage], session_id: str | None = None) -> dict:
        session_id = session_id or str(uuid.uuid4())
        started = time.perf_counter()
        payload = self.normalize_messages(messages)

        if self.settings.llm_mock_mode:
            answer = self._mock_answer(messages)
            elapsed = time.perf_counter() - started
            logger.info("mock chat success session_id=%s elapsed=%.3fs", session_id, elapsed)
            return {
                "session_id": session_id,
                "model": "mock-local",
                "answer": answer,
                "prompt_tokens": None,
                "completion_tokens": None,
                "total_tokens": None,
                "mock": True,
            }

        client, errors = self._load_openai()
        try:
            response = await client.chat.completions.create(
                model=self.settings.llm_model,
                messages=payload,
                temperature=0.2,
                max_tokens=1200,
                stream=False,
            )
        except errors["auth"] as exc:
            logger.error("LLM 鉴权失败 session_id=%s: %s", session_id, exc)
            raise RuntimeError("模型鉴权失败，请检查 LLM_API_KEY 和模型配置") from exc
        except errors["rate_limit"] as exc:
            logger.warning("LLM 限流 session_id=%s: %s", session_id, exc)
            raise RuntimeError("模型服务限流，请稍后重试") from exc
        except errors["timeout"] as exc:
            logger.warning("LLM 超时 session_id=%s: %s", session_id, exc)
            raise RuntimeError("模型请求超时，请检查网络或稍后重试") from exc
        except errors["connection"] as exc:
            logger.warning("LLM 连接失败 session_id=%s: %s", session_id, exc)
            raise RuntimeError("无法连接模型服务，请检查 LLM_BASE_URL 和网络") from exc
        except errors["status"] as exc:
            logger.error("LLM 接口错误 session_id=%s status=%s: %s", session_id, exc.status_code, exc)
            raise RuntimeError(f"模型接口返回错误：{exc.status_code}") from exc

        answer = response.choices[0].message.content or ""
        usage = response.usage
        elapsed = time.perf_counter() - started
        logger.info(
            "chat success session_id=%s model=%s elapsed=%.3fs total_tokens=%s",
            session_id,
            self.settings.llm_model,
            elapsed,
            getattr(usage, "total_tokens", None),
        )
        return {
            "session_id": session_id,
            "model": self.settings.llm_model,
            "answer": answer,
            "prompt_tokens": getattr(usage, "prompt_tokens", None),
            "completion_tokens": getattr(usage, "completion_tokens", None),
            "total_tokens": getattr(usage, "total_tokens", None),
            "mock": False,
        }

    async def stream_chat(self, messages: list[ChatMessage], session_id: str | None = None) -> AsyncIterator[dict[str, Any]]:
        session_id = session_id or str(uuid.uuid4())
        started = time.perf_counter()
        payload = self.normalize_messages(messages)

        if self.settings.llm_mock_mode:
            answer = self._mock_answer(messages)
            for chunk in answer:
                yield {"delta": chunk}
                await asyncio.sleep(0.02)
            logger.info("mock stream success session_id=%s elapsed=%.3fs", session_id, time.perf_counter() - started)
            return

        client, errors = self._load_openai()
        usage = None
        try:
            stream = await client.chat.completions.create(
                model=self.settings.llm_model,
                messages=payload,
                temperature=0.2,
                max_tokens=1200,
                stream=True,
                stream_options={"include_usage": True},
            )
            async for event in stream:
                if event.usage:
                    usage = event.usage
                delta = event.choices[0].delta.content if event.choices else None
                if delta:
                    yield {"delta": delta}
            if usage:
                yield {
                    "usage": {
                        "prompt_tokens": getattr(usage, "prompt_tokens", None),
                        "completion_tokens": getattr(usage, "completion_tokens", None),
                        "total_tokens": getattr(usage, "total_tokens", None),
                    }
                }
        except errors["auth"] as exc:
            logger.error("LLM 流式鉴权失败 session_id=%s: %s", session_id, exc)
            raise RuntimeError("模型鉴权失败，请检查 LLM_API_KEY 和模型配置") from exc
        except errors["rate_limit"] as exc:
            logger.warning("LLM 流式限流 session_id=%s: %s", session_id, exc)
            raise RuntimeError("模型服务限流，请稍后重试") from exc
        except errors["timeout"] as exc:
            logger.warning("LLM 流式超时 session_id=%s: %s", session_id, exc)
            raise RuntimeError("模型请求超时，请检查网络或稍后重试") from exc
        except errors["connection"] as exc:
            logger.warning("LLM 流式连接失败 session_id=%s: %s", session_id, exc)
            raise RuntimeError("无法连接模型服务，请检查 LLM_BASE_URL 和网络") from exc
        except errors["status"] as exc:
            logger.error("LLM 流式接口错误 session_id=%s status=%s: %s", session_id, exc.status_code, exc)
            raise RuntimeError(f"模型接口返回错误：{exc.status_code}") from exc
        finally:
            logger.info(
                "stream finished session_id=%s model=%s elapsed=%.3fs total_tokens=%s",
                session_id,
                self.settings.llm_model,
                time.perf_counter() - started,
                getattr(usage, "total_tokens", None) if usage else None,
            )

    @staticmethod
    def _mock_answer(messages: list[ChatMessage]) -> str:
        last_user = next((m.content for m in reversed(messages) if m.role == "user"), "")
        return (
            "【本地 Mock 模式】已收到你的问题："
            f"{last_user}\n\n"
            "当前未连接真实大模型。后续配置 LLM_API_KEY、LLM_BASE_URL 和 LLM_MODEL 后，"
            "可切换为真实模型调用。正式项目中，这里应返回基于知识库检索结果生成的回答，并附引用来源。"
        )
