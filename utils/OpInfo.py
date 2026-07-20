from dataclasses import dataclass, field
from typing import List, Dict
@dataclass
class OpInfo:
    # ==========================操作相关信息====================
    recommended_op: bool = False # 是否推荐采取此次操作
    op_name:str = ""  # 操作名称
    op_card:str = "" # 操作牌名称
    action_cards: List[str] = field(default_factory=list)  # op操作牌名称

    after_action_ting: List[int] = field(default_factory=list) # 此次操作后，各牌型路线对应的向听数

    ph_after_action_take_cards_comb: List[List[str]] = field(default_factory=list)  # 此次操作后，平胡路线可抵达成牌状态的受入路径
    ph_after_action_ting_cards: List[Dict[str, int]] = field(default_factory=list) # 此次操作后，平胡最优路线的关键受入牌及剩余张数

    is_add_fan: bool = False  # 该操作是否带来额外番数收益
    # ==========================相关信息提示====================
    op_reason: str = ""  # 推荐或不推荐该操作的综合理由
    unop_reason: str = "" # 不建议执行该操作时的说明
    after_recommended_op: str = ""  # 执行推荐操作后的后续建议
