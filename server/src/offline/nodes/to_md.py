from src.type import OfflineState
from src.utils.node_utils import node_wrap


@node_wrap("to_md")
def to_md(state: OfflineState) -> OfflineState:
    return state
