from src.type import OfflineState
from src.utils.node_utils import node_wrap


@node_wrap("md_table")
def md_table(state: OfflineState) -> OfflineState:
    return state
