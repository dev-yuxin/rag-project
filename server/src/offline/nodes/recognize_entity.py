from src.type import OfflineState
from src.utils.node_utils import node_wrap


@node_wrap("recognize_entity")
def recognize_entity(state: OfflineState) -> OfflineState:
    return state
