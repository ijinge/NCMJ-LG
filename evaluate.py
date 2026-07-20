import time
from collections import Counter

import Utils2
from GameConfig import GameConfig
from node_PH import PingHu, SearchTree_PH
from node_Qidui import Qidui
from node_SSL import ShiSanLan
from utils import Fan

import lib_MJ as MJ

game_config = GameConfig()

HU_TYPE_NAMES = {0: "平胡", 1: "七对", 2: "十三烂"}
FAN_PRIORITY = {
    0: Fan.FanType.PH,
    1: Fan.FanType.QD,
    2: Fan.FanType.SSL,
}


def _format_hu_type_xts(xts_list):
    return "、".join(
        f"{HU_TYPE_NAMES[index]}：{xts}"
        for index, xts in enumerate(xts_list)
    )


def _collect_hand_pairs(cards, king_card, king_card_second):
    pair_names = []
    king_name_map = {
        card: MJ.mapToName(card)
        for card in (king_card, king_card_second)
        if card
    }
    for card, count in sorted(Counter(cards).items()):
        if card == 0:
            for _ in range(count):
                pair_names.append(["精牌", "任意手牌"])
            continue

        if card in king_name_map:
            for _ in range(count):
                pair_names.append([king_name_map[card], "任意手牌"])
            continue

        pair_count = count // 2
        if pair_count <= 0:
            continue
        card_name = MJ.mapToName(card)
        for _ in range(pair_count):
            pair_names.append([card_name, card_name])
    return pair_names


def _collect_hand_triplets(cards):
    triplet_names = []
    for card, count in sorted(Counter(cards).items()):
        triplet_count = count // 3
        if triplet_count <= 0:
            continue
        for _ in range(triplet_count):
            if card == 0:
                triplet_names.append(["由精牌和任意两张手牌组成的刻子"])
            else:
                card_name = MJ.mapToName(card)
                triplet_names.append([card_name, card_name, card_name])
    return triplet_names


def _collect_hand_sequences(cards):
    sequence_names = []
    counter = Counter(card for card in cards if 0 < card < 0x30)

    for suit_base in (0x00, 0x10, 0x20):
        for tile in range(suit_base + 1, suit_base + 8):
            while counter[tile] > 0 and counter[tile + 1] > 0 and counter[tile + 2] > 0:
                sequence_names.append([
                    MJ.mapToName(tile),
                    MJ.mapToName(tile + 1),
                    MJ.mapToName(tile + 2),
                ])
                counter[tile] -= 1
                counter[tile + 1] -= 1
                counter[tile + 2] -= 1

    return sequence_names


def _count_king_cards(cards, king_card, king_card_second):
    return sum(1 for card in cards if card in {king_card, king_card_second})


def _cards_without_kings(cards, king_card, king_card_second):
    return [card for card in cards if card not in {king_card, king_card_second}]


def _detect_qixing(cards, king_card, king_card_second, ssl_xts):
    if ssl_xts == 14:
        return False
    filtered = _cards_without_kings(cards, king_card, king_card_second)
    honors = {card for card in filtered if card >= 0x30}
    return len(honors) == 7


def _detect_pengpenghu(cards, suits, king_card, king_card_second):
    king_num = _count_king_cards(cards, king_card, king_card_second)
    out_king_cards = _cards_without_kings(cards, king_card, king_card_second)
    result = MJ.pengpengHu(out_king_cards, suits, king_num)
    if not result or not isinstance(result[0], list):
        return False
    return result[0][4] != 14


def _apply_rule_context(common_info, cards, suits, king_card, king_card_second, xts_list):
    common_info.has_open_meld = bool(suits)
    common_info.has_king_in_hand = _count_king_cards(cards, king_card, king_card_second) > 0
    common_info.can_qixing = _detect_qixing(cards, king_card, king_card_second, xts_list[2])
    common_info.can_pengpenghu = _detect_pengpenghu(cards, suits, king_card, king_card_second)
    common_info.may_jingdiao = common_info.has_king_in_hand and min(xts_list) <= 1


def get_score_dict(
    cards,
    suits,
    king_card,
    king_card_second,
    fei_king=0,
    padding=None,
    max_xts=14,
    update_explanation=True,
):
    """
    计算各牌型的评估值。
    update_explanation=False 时，只返回评分与向胡数，不覆盖当前 commonInfo 中的解释结果。
    """
    if padding is None:
        padding = []

    if update_explanation:
        game_config.recommended_hu_types_ting = []
        game_config.commonInfo.hands_dz = []
        game_config.commonInfo.hands_kz = []
        game_config.commonInfo.hands_sz = []
        game_config.commonInfo.recommended_hu_type = []
        game_config.commonInfo.recommended_hu_type_reason = ""
        game_config.commonInfo.unrecommended_hu_PH_reason = ""
        game_config.commonInfo.unrecommended_hu_QD_reason = ""
        game_config.commonInfo.unrecommended_hu_SSL_reason = ""

    ph_model = PingHu(
        cards=cards,
        suits=suits,
        king_card=king_card,
        king_card_second=king_card_second,
        fei_king=fei_king,
        padding=padding,
    )
    qd_model = Qidui(
        cards=cards,
        suits=suits,
        king_card=king_card,
        king_card_second=king_card_second,
        fei_king=fei_king,
        padding=padding,
    )
    ssl_model = ShiSanLan(
        cards=cards,
        suits=suits,
        king_card=king_card,
        king_card_second=king_card_second,
        fei_king=fei_king,
        padding=padding,
    )

    cs_ph = ph_model.pinghu_CS2()
    cs_qd = qd_model.qidui_CS()
    cs_ssl = ssl_model.ssl_CS()

    xts_list = [cs_ph[0][-2], cs_qd[-1], cs_ssl[0][-1]]

    if update_explanation:
        game_config.commonInfo.hands_dz = _collect_hand_pairs(cards, king_card, king_card_second)
        game_config.commonInfo.hands_kz = _collect_hand_triplets(cards)
        game_config.commonInfo.hands_sz = _collect_hand_sequences(cards)
        _apply_rule_context(game_config.commonInfo, cards, suits, king_card, king_card_second, xts_list)
        for index, xts in enumerate(xts_list):
            game_config.recommended_hu_types_ting.append({HU_TYPE_NAMES[index]: xts})

    game_config.PH_xts = xts_list[0]
    game_config.QD_xts = xts_list[1]
    game_config.SSL_xts = xts_list[2]

    min_xts = min(xts_list)
    if min_xts > max_xts + 1:
        return {cards[-1]: 0}, min_xts, xts_list

    type_list = [index for index, xts in enumerate(xts_list) if xts - 1 <= min_xts]

    if update_explanation:
        _write_hu_type_reasons(xts_list, suits, type_list)

    score_list = []
    time_start = time.time()
    time_list = []
    for index in type_list:
        if update_explanation:
            game_config.commonInfo.recommended_hu_type.append(HU_TYPE_NAMES[index])

        if index == 0:
            search_ph = SearchTree_PH(
                hand=cards,
                suits=suits,
                combination_sets=cs_ph,
                king_card=king_card,
                king_card_second=king_card_second,
                fei_king=0,
            )
            score_list.append(search_ph.get_discard_score())
        elif index == 1:
            score_list.append(qd_model.get_discard_score())
        elif index == 2:
            score_list.append(ssl_model.get_discard_score())
        time_list.append(time.time() - time_start - sum(time_list))

    score_dict = {}
    for score in score_list:
        for key, value in score.items():
            adjusted = value - float(Utils2.value_t1(key)) / (10 ** (min_xts + 1) / 2)
            if key not in score_dict:
                score_dict[key] = adjusted
            else:
                score_dict[key] += adjusted

    return score_dict, min_xts, xts_list


def _write_hu_type_reasons(xts_list, suits, type_list):
    common_info = game_config.commonInfo
    common_info.hu_PH_ting = xts_list[0]
    common_info.hu_QD_ting = xts_list[1]
    common_info.hu_SSL_ting = xts_list[2]

    min_xts = min(xts_list)
    fastest = [index for index, xts in enumerate(xts_list) if xts == min_xts]
    fastest_names = [HU_TYPE_NAMES[index] for index in fastest]
    fastest_str = "、".join(fastest_names)

    if min_xts == 0:
        common_info.recommended_hu_type_reason = (
            "【当前牌型评估】\n"
            f"当前各胡牌路线的向胡数为：{_format_hu_type_xts(xts_list)}。\n"
            "这里的向胡数表示离胡牌的距离，向胡数 = 0 即胡牌，向听数 = 向胡数 - 1。\n"
            f"当前做{fastest_str}已经可以直接胡牌，无需继续转向其他牌型。"
        )
    else:
        reason = (
            "【当前牌型评估】\n"
            f"当前各胡牌路线的向胡数为：{_format_hu_type_xts(xts_list)}。\n"
            "这里的向胡数表示离胡牌的距离，向胡数越小越接近胡牌。\n"
            f"当前做{fastest_str}最快。"
        )
        if suits and xts_list[1] == 14:
            reason += "\n当前已有副露，规则上不能再按七对成牌。"
        if suits and xts_list[2] == 14:
            reason += "\n当前已有副露，规则上不能再按十三烂成牌。"
        if common_info.can_qixing:
            reason += "\n十三烂这条线上已经具备七星方向，可以顺带留意字牌是否保持不重。"
        # if common_info.can_pengpenghu:
        #     reason += "\n当前结构偏刻子和对子，也可以兼看碰碰胡方向。"
        if common_info.may_jingdiao:
            reason += "\n手里仍留有精牌，临近成牌时可以顺带留意精吊方向，但精吊不能点炮胡。"
        if len(fastest) > 1:
            best = max(fastest, key=lambda index: FAN_PRIORITY[index])
            reason += f"\n在同样快的前提下，{HU_TYPE_NAMES[best]}的收益上限更高，优先推荐。"
        common_info.recommended_hu_type_reason = reason

    if xts_list[1] == 14:
        if suits:
            common_info.unrecommended_hu_QD_reason = "当前已有副露，规则上不能再按七对成牌，因此不推荐继续做七对。"
        else:
            common_info.unrecommended_hu_QD_reason = "当前牌形距离七对过远，成型效率太低，因此不推荐转七对。"

    if xts_list[2] == 14:
        if suits:
            common_info.unrecommended_hu_SSL_reason = "当前已有副露，规则上不能再按十三烂成牌，因此不推荐继续做十三烂。"
        else:
            common_info.unrecommended_hu_SSL_reason = "当前牌形距离十三烂过远，成型效率太低，因此不推荐转十三烂。"

    attr_map = {
        0: "unrecommended_hu_PH_reason",
        1: "unrecommended_hu_QD_reason",
        2: "unrecommended_hu_SSL_reason",
    }

    fastest_priority = max(FAN_PRIORITY[index] for index in fastest)
    for other in range(3):
        if xts_list[other] == 14 or other in type_list:
            continue

        diff = xts_list[other] - min_xts
        if min_xts == 0:
            detail = (
                f"【{HU_TYPE_NAMES[other]}评估】\n"
                f"当前已经可以按{fastest_str}直接胡牌，没有必要继续向{HU_TYPE_NAMES[other]}转型。"
            )
        elif diff <= 2 and FAN_PRIORITY[other] > fastest_priority:
            detail = (
                f"【{HU_TYPE_NAMES[other]}评估】\n"
                f"这条路线比当前最快路线多 {diff} 向胡，但收益上限更高。"
                f"如果想追求更高番数，可以视局势再考虑转向{HU_TYPE_NAMES[other]}。"
            )
        else:
            detail = (
                f"【{HU_TYPE_NAMES[other]}评估】\n"
                f"这条路线比当前最快路线多 {diff} 向胡，成型效率明显更低，因此不推荐当前继续向{HU_TYPE_NAMES[other]}做牌。"
            )
        setattr(common_info, attr_map[other], detail)
