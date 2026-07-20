from dataclasses import dataclass, field
from typing import List, Dict

@dataclass
class CommonInfo:
    # ==========================胡牌相关信息====================
    hand_cards: List[str] = field(default_factory=list) # 手牌信息
    suits: List[List[str]] = field(default_factory=list) # 副露信息
    suits_detail: List[str] = field(default_factory=list) # 带类型的副露信息
    jiang: str = "" #将信息
    king_card_first: str = "" # 正精
    king_card_second: str = "" # 副精

    discards: List[str] = field(default_factory=list)  #弃牌堆

    fan: int = 1 # 当前番数
    hu_PH_ting: int = 14 # 平胡路线的最小向胡数
    hu_QD_ting: int = 14 # 七对路线的最小向胡数
    hu_SSL_ting: int = 14 # 十三烂路线的最小向胡数

    hu_PH_N2_dz: Dict[str,str] = field(default_factory=dict) # 平胡路线中与该牌相关的搭子说明

    hu_PH_taking_cards : Dict[str,int] = field(default_factory=dict) # 当前平胡路线的受入牌及其场外推测剩余张数
    hu_QD_taking_cards: Dict[str,int] = field(default_factory=dict) # 当前七对路线的受入牌及其场外推测剩余张数
    hu_SSL_taking_cards: Dict[str,int] = field(default_factory=dict) # 当前十三烂路线的受入牌及其场外推测剩余张数

    hu_PH_taking_cards_valid: List[List[Dict[str, int]]] = field(default_factory=list)  # 当前平胡路线的关键受入牌列表及剩余张数
    hu_QD_taking_cards_valid: List[List[Dict[str, int]]] = field(default_factory=list)  # 当前七对路线的关键受入牌列表及剩余张数
    hu_SSL_taking_cards_valid: List[List[Dict[str, int]]] = field(default_factory=list)  # 当前十三烂路线的关键受入牌列表及剩余张数

    # ========================手牌中拥有的对子===================
    hands_dz: List[List[str]] = field(default_factory=list)
    hands_kz: List[List[str]] = field(default_factory=list)
    hands_sz: List[List[str]] = field(default_factory=list)
    has_open_meld: bool = False
    has_king_in_hand: bool = False
    can_qixing: bool = False
    can_pengpenghu: bool = False
    may_jingdiao: bool = False
    pass_peng_blocked_cards: List[str] = field(default_factory=list)
    pass_hu_wait_draw: bool = False
    can_chi_honor: bool = True

    # ==========================相关信息提示====================
    analysis_scope_summary: str = ""
    hand_structure_summary: str = ""
    meld_type_guard_summary: str = ""
    ph_route_summary: str = ""
    ph_exact_ting_tiles: List[str] = field(default_factory=list)
    ph_exact_ting_summary: str = ""
    recommended_card: str = "" # 推荐的手牌
    recommended_hu_type: List[str] = field(default_factory=list) # 推荐主攻的牌型路线
    recommended_hu_type_reason: str = "" # 推荐该牌型路线的综合理由

    unrecommended_hu_PH_reason: str = "" # 不推荐走平胡路线的理由
    unrecommended_hu_QD_reason: str = "" # 不推荐走七对路线的理由
    unrecommended_hu_SSL_reason: str = "" # 不推荐走十三烂路线的理由
    # ==========================操作相关信息====================

    before_action_ting: List[int] = None # 此次操作前，各牌型路线对应的向胡数

    def __repr__(self) -> str:
        parts = [
            f"hand_cards={self.hand_cards}",
            f"suits_detail={self.suits_detail}",
            f"king_card_first={self.king_card_first!r}",
            f"king_card_second={self.king_card_second!r}",
            f"hands_dz={self.hands_dz}",
            f"hands_kz={self.hands_kz}",
            f"hands_sz={self.hands_sz}",
            f"hu_PH_ting={self.hu_PH_ting}",
            f"hu_QD_ting={self.hu_QD_ting}",
            f"hu_SSL_ting={self.hu_SSL_ting}",
            f"recommended_card={self.recommended_card!r}",
            f"recommended_hu_type={self.recommended_hu_type}",
        ]

        if self.analysis_scope_summary:
            parts.append(f"analysis_scope_summary={self.analysis_scope_summary!r}")
        if self.meld_type_guard_summary:
            parts.append(f"meld_type_guard_summary={self.meld_type_guard_summary!r}")
        if self.ph_exact_ting_tiles:
            parts.append(f"ph_exact_ting_tiles={self.ph_exact_ting_tiles}")
        if self.ph_route_summary:
            parts.append(f"ph_route_summary={self.ph_route_summary!r}")

        return f"CommonInfo({', '.join(parts)})"

    __str__ = __repr__
