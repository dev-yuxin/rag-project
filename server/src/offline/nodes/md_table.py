from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field
from src.type import OfflineState
from src.utils.llm_utils import get_prompt, llm
from src.utils.md_utils import extract_tables, replace_tables
from src.utils.node_utils import node_wrap, record_node_error


class LLMOutput(BaseModel):
    desc: str = Field(description="表格描述信息")


@node_wrap("md_table")
def md_table(state: OfflineState) -> OfflineState:
    task_id = state["task_id"]
    md_path = state["md_path"]
    context, tables = extract_tables(md_path)

    # llm 生成 desc：表格原文按偏移从 context 切取
    inputs = [
        HumanMessage(
            content=get_prompt(
                "desc_table",
                pre_text=t["pre_text"],
                table=context[t["start"] : t["end"]],
                next_text=t["next_text"],
            )
        )
        for t in tables
    ]
    if inputs:
        results = llm.with_structured_output(LLMOutput).batch(
            inputs, return_exceptions=True
        )
        for i, (t, res) in enumerate(zip(tables, results), start=1):
            if res is None:
                res = ValueError("模型未返回结构化结果")
            if isinstance(res, Exception):
                text = context[t["start"] : t["end"]]
                brief = text if len(text) <= 50 else text[:25] + "…" + text[-25:]
                record_node_error(
                    task_id, "md_table", res, f"第{i}个表格解析失败: {brief}"
                )
            else:
                t["desc"] = res.desc

    # desc 为空（异常或模型判定非表格）回填表格原文保留，避免数据丢失
    for t in tables:
        if not t["desc"]:
            t["desc"] = context[t["start"] : t["end"]]

    # 替换写回原文件
    md_path.write_text(replace_tables(context, tables), encoding="utf-8")
    
    return {}
