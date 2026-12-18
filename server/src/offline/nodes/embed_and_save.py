from src.type import OfflineState
from src.utils.node_utils import node_wrap


@node_wrap("embed_and_save")
def embed_and_save(state: OfflineState) -> OfflineState:
    return state
