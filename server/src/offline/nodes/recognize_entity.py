from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field
from src.type import OfflineState
from src.utils.llm_utils import get_prompt, llm
from src.utils.node_utils import node_wrap, record_node_error


class LLMOutput(BaseModel):
    entity_name: str = Field(description="核心业务实体名")


@node_wrap("recognize_entity")
def recognize_entity(state: OfflineState) -> OfflineState:
    task_id = state["task_id"]
    content = state["md_path"].read_text("utf-8")[:1000]
    try:
        res = llm.with_structured_output(LLMOutput).invoke(
            [
                HumanMessage(
                    content=get_prompt(
                        "recognize_entity",
                        title=state["origin_path"].stem,
                        content=content,
                    )
                )
            ]
        )
        if res is None:
            raise ValueError("模型未返回结构化结果")
        entity_name = res.entity_name
    except Exception as e:  # noqa: BLE001
        record_node_error(task_id, "recognize_entity", e, "实体识别失败")
        entity_name = ""
    
    return {"entity_name": entity_name}
