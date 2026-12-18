from src.type import OfflineState
from src.utils.node_utils import node_wrap


@node_wrap("md_img")
def md_img(state: OfflineState) -> OfflineState:
    return state
