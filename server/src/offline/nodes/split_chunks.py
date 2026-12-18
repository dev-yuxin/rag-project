from src.type import OfflineState
from src.utils.node_utils import node_wrap


@node_wrap("split_chunks")
def split_chunks(state: OfflineState) -> OfflineState:
    return state
