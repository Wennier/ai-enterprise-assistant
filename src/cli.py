import argparse
import asyncio
import time

from .llm_client import LLMClient
from .schemas import ChatMessage


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AI 企业知识助手命令行入口")
    _ = parser.add_argument("message", help="要发送的问题")
    _ = parser.add_argument("--stream", action="store_true", help="流式输出回答")
    return parser.parse_args()


async def run(message: str, stream: bool) -> None:
    client = LLMClient()
    messages = [ChatMessage(role="user", content=message)]
    started = time.perf_counter()

    if stream:
        usage = None
        async for chunk in client.stream_chat(messages):
            if "delta" in chunk:
                print(chunk["delta"], end="", flush=True)
            elif "usage" in chunk:
                usage = chunk["usage"]
        elapsed = time.perf_counter() - started
        print()
        if usage:
            stats = (
                f"[{client.settings.llm_model}] "
                f"elapsed={elapsed:.3f}s "
                f"prompt={usage['prompt_tokens']} "
                f"completion={usage['completion_tokens']} "
                f"total={usage['total_tokens']}"
            )
        else:
            stats = f"[stream] elapsed={elapsed:.3f}s"
        print(stats)
        return

    result = await client.chat(messages)
    elapsed = time.perf_counter() - started
    print(result["answer"])
    stats = (
        f"[{result['model']}] "
        f"elapsed={elapsed:.3f}s "
        f"prompt={result.get('prompt_tokens')} "
        f"completion={result.get('completion_tokens')} "
        f"total={result.get('total_tokens')}"
    )
    print(stats)


def main() -> None:
    args = parse_args()
    try:
        asyncio.run(run(args.message, args.stream))
    except RuntimeError as exc:
        print(f"错误：{exc}")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
