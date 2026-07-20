from dataclasses import dataclass, field
from typing import List, Dict


@dataclass
class CardInfo:
    # ==========================手牌相关信息====================
    name: str = ""  # 这张牌的名称

    is_first_king_card: bool = False  # 这张牌是否是正精
    is_second_king_card: bool = False  # 这张牌是否是副精

    is_jiang: bool = False  # 这张牌是否作为将牌中的一个
    is_kezi: bool = False  # 这张牌是否可作为刻子中的一个
    is_shunzi: bool = False  # 这张牌是否可作为顺子中的一个
    is_recommended: bool = False  # 是否推荐出这张牌

    ph_take_cards: Dict[str, int] = field(default_factory=dict)  # 舍出该牌后，平胡路线的受入牌及其场外推测剩余张数
    ph_take_cards_comb: List[List[str]] = field(default_factory=list)  # 舍出该牌后，平胡路线可抵达成牌状态的受入路径
    ph_valid_cards_cnt: int = 0  # 舍出该牌后，平胡路线的关键受入总量

    qd_take_cards: Dict[str, int] = field(default_factory=dict)  # 舍出该牌后，七对路线的受入牌及其场外推测剩余张数
    qd_take_cards_comb: List[List[str]] = field(default_factory=list)  # 舍出该牌后，七对路线可抵达成牌状态的受入路径
    qd_valid_cards_cnt: int = 0  # 舍出该牌后，七对路线的关键受入总量

    ssl_take_cards: Dict[str, int] = field(default_factory=dict)  # 舍出该牌后，十三烂路线的受入牌及其场外推测剩余张数
    ssl_take_cards_comb: List[List[str]] = field(default_factory=list)  # 舍出该牌后，十三烂路线可抵达成牌状态的受入路径
    ssl_valid_cards_cnt: int = 0  # 舍出该牌后，十三烂路线的关键受入总量

    # 平胡
    jiangs: List[List[str]] = field(default_factory=list)  # 这张牌可承担的将眼组合
    sz: List[List[str]] = field(default_factory=list)  # 这张牌已参与的顺子面子
    kz: List[List[str]] = field(default_factory=list)  # 这张牌已参与的刻子面子
    ab: List[List[str]] = field(default_factory=list)  # 这张牌可形成的搭子结构

    # 十三烂
    ssl_cmb: List[List[str]] = field(default_factory=list)  # 这张牌在十三烂离张骨架中的组合

    # ==========================操作相关信息====================
    penged_probability: int = 0  # 舍出该牌后，场外推测可形成碰牌的剩余张数
    penged_description: str = ""  # 提防被碰的描述
    dianhu_description: str = ""  # 提防点胡的描述
    after_recommended_card: str = ""  # 按推荐出牌后的的建议
    experience_message: str = ""  # 麻将口诀

    # ==========================PH相关信息提示====================
    PH_discard_description: str = ""  # 平胡路线下推荐舍出该牌的牌效说明
    PH_undiscard_description: str = ""  # 平胡路线下不建议舍出该牌的牌效说明

    # ==========================QD相关信息提示====================
    QD_discard_description: str = ""  # 七对路线下推荐舍出该牌的牌效说明
    QD_undiscard_description: str = ""  # 七对路线下不建议舍出该牌的牌效说明

    # ==========================SSY相关信息提示====================
    SSL_discard_description: str = ""  # 十三烂路线下推荐舍出该牌的牌效说明
    SSL_undiscard_description: str = ""  # 十三烂路线下不建议舍出该牌的牌效说明
