import os
from pathlib import Path

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.prompts import PromptTemplate
from langchain_core.rate_limiters import InMemoryRateLimiter

load_dotenv(override=True)

rate_limiter = InMemoryRateLimiter(
    requests_per_second=10,
    check_every_n_seconds=0.1,
    max_bucket_size=1,
)

vlm = init_chat_model(
    base_url=os.getenv("DASHSCOPE_BASE_URL"),
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    model_provider="openai",
    model=os.getenv("VLM"),
    temperature=0.5,
    extra_body={"enable_thinking": False},
    rate_limiter=rate_limiter,
    max_retries=3,
    request_timeout=60,
)

llm = init_chat_model(
    base_url=os.getenv("DASHSCOPE_BASE_URL"),
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    model=os.getenv("LLM"),
    model_provider="openai",
    temperature=0.1,
    extra_body={"enable_thinking": False},
    rate_limiter=rate_limiter,
    max_retries=3,
    request_timeout=60,
)


def get_prompt(prompt_name: str, **kwargs):
    prompts_dir = Path(__file__).resolve().parent.parent / "prompts"
    prompt_path = prompts_dir / f"{prompt_name}.prompt"
    template = prompt_path.read_text("utf-8")
    return PromptTemplate.from_template(template).format(**kwargs)
