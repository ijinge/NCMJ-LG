import copy
import time
from collections import Counter

import Utils2
import lib_MJ as MJ
from evaluate import get_score_dict
from GameConfig import GameConfig
from LogicGenertaor import op_analyze, ph_analyze_discard, qd_analyze_discard, ssl_analyze_discard
from utils import CommonInfo, OpInfo

game_config = GameConfig()

HU_TYPE_META = {
    "平胡": ("ph_valid_cards_cnt", "ph_take_cards_comb"),
    "七对": ("qd_valid_cards_cnt", "qd_take_cards_comb"),
    "十三烂": ("ssl_valid_cards_cnt", "ssl_take_cards_comb"),
}


def _active_hu_types():
    if game_config.commonInfo.recommended_hu_type:
        return game_config.commonInfo.recommended_hu_type

    xts_pairs = [
        ("平胡", game_config.PH_xts),
        ("七对", game_config.QD_xts),
        ("十三烂", game_config.SSL_xts),
    ]
    min_xts = min(xts for _, xts in xts_pairs)
    return [name for name, xts in xts_pairs if xts - 1 <= min_xts]


def _recommend_card_metrics(card):
    info = game_config.cardInfo[card]
    valid_total = 0
    route_total = 0
    self_dependency = 0
    for hu_type in _active_hu_types():
        valid_attr, routes_attr = HU_TYPE_META[hu_type]
        routes = getattr(info, routes_attr)
        valid_total += getattr(info, valid_attr)
        route_total += len(routes)
        self_dependency += sum(1 for route in routes if info.name in route)
    remain = 0
    index = MJ.convert_hex2index(card)
    if index is not None and 0 <= index < len(game_config.LEFT_NUM):
        remain = game_config.LEFT_NUM[index]
    return valid_total, route_total, -self_dependency, -remain, -MJ.convert_hex2index(card)


def _select_recommend_card(score_dict, cards):
    if not score_dict:
        return cards[-1]

    top_score = max(score_dict.values())
    candidates = [
        card for card, score in score_dict.items()
        if abs(score - top_score) < 1e-9
    ]
    if len(candidates) == 1:
        return candidates[0]
    return max(candidates, key=lambda card: (_recommend_card_metrics(card), score_dict[card]))


def _meld_type_name(meld):
    if len(meld) == 3:
        if meld[0] == meld[1] == meld[2]:
            return "刻子"
        if (
            meld[0] < 0x30
            and meld[0] + 1 == meld[1]
            and meld[1] + 1 == meld[2]
            and (meld[0] & 0xF0) == (meld[1] & 0xF0) == (meld[2] & 0xF0)
        ):
            return "顺子"
    if len(meld) == 4 and len(set(meld)) == 1:
        return "杠子"
    return "副露"


def _format_meld_tiles(meld):
    meld_names = [MJ.mapToName(card) for card in meld]
    return "【" + "、".join(meld_names) + "】"


def _build_meld_type_guard_summary(common_info):
    lines = []
    for suit in common_info.suits:
        try:
            meld = [MJ.nameToMap(card) for card in suit]
        except Exception:
            continue

        label = "【" + "、".join(suit) + "】"
        if len(meld) == 3 and meld[0] == meld[1] == meld[2]:
            lines.append(f"当前副露 {label} 是刻子，不是顺子；刻子必须是三张相同的牌。")
            continue
        if len(meld) == 3 and all(card < 0x30 for card in meld):
            ordered = sorted(meld)
            if ordered[0] + 1 == ordered[1] and ordered[1] + 1 == ordered[2] and (ordered[0] & 0xF0) == (ordered[1] & 0xF0) == (ordered[2] & 0xF0):
                lines.append(f"当前副露 {label} 是顺子。")
                continue
        if len(meld) == 4 and len(set(meld)) == 1:
            lines.append(f"当前副露 {label} 是杠子，不是顺子；杠子必须是四张相同的牌。")
    return "\n".join(lines)


def _format_meld_details(suits):
    details = []
    for suit in suits:
        details.append(f"{_format_meld_tiles(suit)}（{_meld_type_name(suit)}）")
    return details


def _format_pair_names(common_info):
    pairs = []
    for pair in common_info.hands_dz:
        if not pair:
            continue
        if len(pair) == 2 and pair[1] == "任意手牌":
            pairs.append(f"{pair[0]}+{pair[1]}")
        else:
            pairs.append("".join(pair))
    if not pairs:
        return "目前还没有明确对子"
    return "、".join(f"【{pair}】" for pair in pairs)


def _format_triplet_names(common_info):
    counter = Counter(common_info.hand_cards)
    triplets = [name for name, cnt in counter.items() if cnt >= 3]
    if not triplets:
        return ""
    return "、".join(f"【{name}】" for name in triplets)


def _format_ph_blocks(common_info):
    blocks = []
    seen = set()
    for desc in common_info.hu_PH_N2_dz.values():
        if desc not in seen:
            seen.add(desc)
            blocks.append(desc)
    return blocks


def _shunzi_wait_patterns(common_info, wait_name):
    try:
        wait_card = MJ.nameToMap(wait_name)
    except Exception:
        return []

    if wait_card >= 0x30:
        return []

    suit = wait_card & 0xF0
    hand_counter = Counter(common_info.hand_cards)
    patterns = []

    for offsets in [(-2, -1), (-1, 1), (1, 2)]:
        cards = [wait_card + offset for offset in offsets]
        if any(card < suit + 1 or card > suit + 9 for card in cards):
            continue
        if any((card & 0xF0) != suit for card in cards):
            continue

        names = [MJ.mapToName(card) for card in cards]
        if all(hand_counter.get(name, 0) > 0 for name in names):
            patterns.append("【" + "、".join(names) + "】这组搭子补成顺子")

    return patterns


def _build_ph_key_tile_notes(common_info):
    hand_counter = Counter(common_info.hand_cards)
    notes = []

    for tile_name in common_info.hu_PH_taking_cards.keys():
        if tile_name in {common_info.king_card_first, common_info.king_card_second}:
            notes.append(f"【{tile_name}】是精牌，优先按活牌和补位牌理解。")
            continue

        count = hand_counter.get(tile_name, 0)
        if count >= 3:
            notes.append(f"【{tile_name}】当前手里已经有三张，本身就是现成刻子；若再摸到，则成杠。")
            continue
        if count == 2:
            notes.append(f"【{tile_name}】当前手里已有两张，再来一张是把对子补成刻子。")
            continue

        patterns = _shunzi_wait_patterns(common_info, tile_name)
        if patterns:
            notes.append(f"【{tile_name}】这张的作用主要是{patterns[0]}，属于补顺。")

    deduped = []
    seen = set()
    for note in notes:
        if note not in seen:
            seen.add(note)
            deduped.append(note)
    return deduped


def _build_hand_structure_summary(common_info):
    lines = [f"当前手牌里已经成对的牌有：{_format_pair_names(common_info)}。"]
    triplets = _format_triplet_names(common_info)
    guard_summary = _build_meld_type_guard_summary(common_info)
    if triplets:
        lines.append(f"手里已经成型的刻子有：{triplets}。")
    if common_info.suits_detail:
        lines.append(f"当前副露已经成型的面子有：{'、'.join(common_info.suits_detail)}。")
        if guard_summary:
            lines.append(guard_summary)
        lines.append("这些副露面子已经是完成结构，后续分析里不应再把它们当作“再摸一张补成刻”的未来进张。")
    else:
        lines.append("当前仍是门前手，后续结构变化主要看手里未成型的搭子、对子和精牌。")
    return "\n".join(lines)

def _build_analysis_scope_summary():
    return "本次仅为当前轮的出牌分析，不包含吃、碰、杠的操作建议。"


def _has_same_tile_open_triplet_or_kong(suits, card):
    for suit in suits:
        if len(suit) >= 3 and len(set(suit)) == 1 and suit[0] == card:
            return True
    return False


def _honor_sequence_options(card):
    if 49 <= card <= 52:
        return [
            [49, 50, 51],
            [49, 50, 52],
            [49, 51, 52],
            [50, 51, 52],
        ]
    if 53 <= card <= 55:
        return [[53, 54, 55]]
    return []


def _consume_group(counter, tiles, king_num):
    next_counter = dict(counter)
    missing = 0
    for tile in tiles:
        count = next_counter.get(tile, 0)
        if count > 0:
            if count == 1:
                next_counter.pop(tile)
            else:
                next_counter[tile] = count - 1
        else:
            missing += 1
    if missing > king_num:
        return None
    return next_counter, king_num - missing


def _can_form_remaining_melds(counter, king_num, melds_needed, cache):
    key = (tuple(sorted(counter.items())), king_num, melds_needed)
    if key in cache:
        return cache[key]

    total_tiles = sum(counter.values()) + king_num
    if total_tiles != melds_needed * 3:
        cache[key] = False
        return False
    if melds_needed == 0:
        cache[key] = not counter
        return cache[key]
    if not counter:
        cache[key] = king_num >= melds_needed * 3
        return cache[key]

    tile = min(counter)

    pung_result = _consume_group(counter, [tile, tile, tile], king_num)
    if pung_result and _can_form_remaining_melds(pung_result[0], pung_result[1], melds_needed - 1, cache):
        cache[key] = True
        return True

    if tile < 0x30 and (tile & 0x0F) <= 7:
        sequence = [tile, tile + 1, tile + 2]
        if (tile & 0xF0) == ((tile + 1) & 0xF0) == ((tile + 2) & 0xF0):
            sequence_result = _consume_group(counter, sequence, king_num)
            if sequence_result and _can_form_remaining_melds(sequence_result[0], sequence_result[1], melds_needed - 1, cache):
                cache[key] = True
                return True
    else:
        for honor_sequence in _honor_sequence_options(tile):
            if tile not in honor_sequence:
                continue
            sequence_result = _consume_group(counter, honor_sequence, king_num)
            if sequence_result and _can_form_remaining_melds(sequence_result[0], sequence_result[1], melds_needed - 1, cache):
                cache[key] = True
                return True

    cache[key] = False
    return False


def _is_standard_hu_with_kings(cards, suits, king_card, king_card_second):
    need_melds = 4 - len(suits)
    if need_melds < 0:
        return False

    king_tiles = {tile for tile in (king_card, king_card_second) if tile}
    filtered_cards = []
    king_num = 0
    for card in cards:
        if card in king_tiles:
            king_num += 1
        else:
            filtered_cards.append(card)

    counter = Counter(filtered_cards)
    pair_candidates = [None] + sorted(counter)
    cache = {}

    for pair_tile in pair_candidates:
        working_counter = dict(counter)
        working_king_num = king_num

        if pair_tile is None:
            if working_king_num < 2:
                continue
            working_king_num -= 2
        else:
            count = working_counter.get(pair_tile, 0)
            need = max(0, 2 - count)
            if need > working_king_num:
                continue
            remove = min(2, count)
            remaining = count - remove
            if remaining > 0:
                working_counter[pair_tile] = remaining
            else:
                working_counter.pop(pair_tile, None)
            working_king_num -= need

        if _can_form_remaining_melds(working_counter, working_king_num, need_melds, cache):
            return True

    return False


def _compute_exact_ph_ting_tiles(cards, suits, recommend_card, king_card, king_card_second):
    cards_after_discard = copy.copy(cards)
    if recommend_card in cards_after_discard:
        cards_after_discard.remove(recommend_card)

    exact_tiles = []
    for tile in MJ.cards_value:
        remain_index = MJ.convert_hex2index(tile)
        if remain_index is None or game_config.LEFT_NUM[remain_index] <= 0:
            continue
        if _is_standard_hu_with_kings(cards_after_discard + [tile], suits, king_card, king_card_second):
            exact_tiles.append(MJ.mapToName(tile))

    return exact_tiles


def _build_ph_exact_ting_summary(common_info):
    if common_info.hu_PH_ting != 1 or not common_info.ph_exact_ting_tiles:
        return ""

    ting_tiles = "、".join(f"【{tile}】" for tile in common_info.ph_exact_ting_tiles)
    return (
        f"当前平胡向胡数为：{common_info.hu_PH_ting}。\n"
        f"现在已经进入一手听牌，真实听口只有：{ting_tiles}。\n"
        "这里列的是当前一手成胡的真实听口，不是泛化进张，也不是所有补张方向。"
    )


def _build_ph_route_summary(game_config, recommend_card):
    common_info = game_config.commonInfo
    recommend_info = game_config.cardInfo[recommend_card]

    if common_info.ph_exact_ting_summary:
        return common_info.ph_exact_ting_summary

    lines = [
        f"当前平胡向胡数为：{game_config.PH_xts}。",
        f"推荐打出【{recommend_info.name}】后，平胡后续仍主要围绕这些未成型活块继续推进：",
    ]

    blocks = _format_ph_blocks(common_info)
    if blocks:
        lines.extend(blocks[:4])
    else:
        lines.append("当前更依赖手里尚未成型的搭子和对子继续衔接。")

    if common_info.hands_dz:
        lines.append(f"现有对子主要是：{_format_pair_names(common_info)}。")

    triplets = _format_triplet_names(common_info)
    if triplets:
        lines.append(f"像{triplets}这类手里已经成型的刻子，作用是直接提供现成面子，不是“再摸一张才能成刻”的进张方向。")

    king_names = [
        name for name in (common_info.king_card_first, common_info.king_card_second)
        if name and name in common_info.hand_cards
    ]
    if king_names:
        joined = "、".join(f"【{name}】" for name in king_names)
        lines.append(f"手里的精牌 {joined} 仍优先按活牌理解，用来补位和提速。")

    if common_info.suits_detail:
        lines.append(
            f"另外，副露 {'、'.join(common_info.suits_detail)} 已经是完成面子，"
            "它们的作用是提供现成结构，不应再解释成“再摸一张就能成刻”的未来进张。"
        )

    key_tile_notes = _build_ph_key_tile_notes(common_info)
    if key_tile_notes:
        lines.append("这手平胡里的关键进张更适合这样理解：")
        lines.extend(key_tile_notes[:6])

    return "\n".join(lines)


def _build_common_info(cards, suits, discards, hun, king_card_second):
    card_names = [MJ.mapToName(card) for card in cards]
    suit_names = [[MJ.mapToName(card) for card in suit] for suit in suits]
    discard_names = [MJ.mapToName(card) for discard in discards for card in discard]
    return CommonInfo.CommonInfo(
        king_card_first=MJ.mapToName(hun),
        king_card_second=MJ.mapToName(king_card_second),
        hand_cards=card_names,
        suits=suit_names,
        suits_detail=_format_meld_details(suits),
        discards=discard_names,
    )


def recommend_card(
    cards=[],
    suits=[],
    discards=[],
    discards_op=[],
    remain_num=136,
    hun=None,
    king_card_second=None,
    round=0,
    seat_id=0,
) -> int:
    game_config.reset_runtime_state()
    game_config.KING_CARD = hun
    game_config.KING_CARD_SECOND = king_card_second
    game_config.ROUND = round
    game_config.TIME_START = time.time()

    game_config.LEFT_NUM, _ = Utils2.trandfer_discards(
        discards=discards,
        discards_op=discards_op,
        handcards=cards,
    )
    remain_num = max(1, min(sum(game_config.LEFT_NUM), remain_num))
    game_config.T_SELFMO = [float(value) / remain_num for value in game_config.LEFT_NUM]

    game_config.cardInfo = {}
    game_config.commonInfo = _build_common_info(cards, suits, discards, hun, king_card_second)

    score_dict, _, _ = get_score_dict(
        cards=cards,
        suits=suits,
        king_card=hun,
        king_card_second=king_card_second,
        fei_king=0,
        padding=[],
        max_xts=14,
        update_explanation=True,
    )
    recommend_card_value = _select_recommend_card(score_dict, cards)

    game_config.commonInfo.recommended_card = MJ.mapToName(recommend_card_value)
    game_config.commonInfo.analysis_scope_summary = _build_analysis_scope_summary()
    game_config.commonInfo.ph_exact_ting_tiles = _compute_exact_ph_ting_tiles(
        cards=cards,
        suits=suits,
        recommend_card=recommend_card_value,
        king_card=hun,
        king_card_second=king_card_second,
    ) if game_config.PH_xts == 1 else []
    game_config.commonInfo.ph_exact_ting_summary = _build_ph_exact_ting_summary(game_config.commonInfo)
    for card in set(cards):
        ph_analyze_discard(card, recommend_card_value, game_config, score_dict)
        ssl_analyze_discard(card, recommend_card_value, game_config, score_dict)
        qd_analyze_discard(card, recommend_card_value, game_config, score_dict)

    game_config.commonInfo.meld_type_guard_summary = _build_meld_type_guard_summary(game_config.commonInfo)
    game_config.commonInfo.hand_structure_summary = _build_hand_structure_summary(game_config.commonInfo)
    game_config.commonInfo.ph_route_summary = _build_ph_route_summary(game_config, recommend_card_value)
    if game_config.commonInfo.analysis_scope_summary:
        game_config.commonInfo.ph_route_summary = (
            f"{game_config.commonInfo.analysis_scope_summary}\n"
            f"{game_config.commonInfo.ph_route_summary}"
        )

    recommend_info = game_config.cardInfo.get(recommend_card_value)
    if recommend_info is not None:
        recommend_info.after_recommended_card = game_config.commonInfo.ph_route_summary
        if game_config.commonInfo.suits_detail:
            recommend_info.experience_message = "????????????????????????????????????"
        else:
            recommend_info.experience_message = "?????????????????????????"

    return recommend_card_value


def _op_tiebreak(op_set):
    info = game_config.opInfo[action_key(op_set)]
    after_ting = info.after_action_ting or [14, 14, 14]
    return (-min(after_ting), -len(op_set), [-card for card in sorted(op_set)])


def recommend_op(
    op_card,
    cards=[],
    suits=[],
    discards=[],
    discards_op=[],
    remain_num=136,
    hun=0,
    king_card_second=0,
    canLiang=False,
    self_turn=False,
    isHu=False,
    round=0,
):
    if isHu:
        return [], True

    game_config.reset_runtime_state()
    game_config.KING_CARD = hun
    game_config.KING_CARD_SECOND = king_card_second
    game_config.ROUND = round
    game_config.TIME_START = time.time()

    game_config.LEFT_NUM, _ = Utils2.trandfer_discards(
        discards=discards,
        discards_op=discards_op,
        handcards=cards,
    )
    game_config.REMAIN_NUM = max(1, sum(game_config.LEFT_NUM))

    game_config.cardInfo = {}
    game_config.opInfo = {}
    game_config.commonInfo = _build_common_info(cards, suits, discards, hun, king_card_second)

    if round > 100:
        game_config.T_SELFMO = []
    else:
        game_config.T_SELFMO = [
            float(value) / game_config.REMAIN_NUM for value in game_config.LEFT_NUM
        ]

    cards_pre = copy.copy(cards)
    score_dict_pre, min_xts_pre, xts_list = get_score_dict(
        cards=cards_pre,
        suits=suits,
        king_card=hun,
        king_card_second=king_card_second,
        fei_king=0,
        padding=[-1],
        update_explanation=True,
    )
    game_config.commonInfo.before_action_ting = xts_list
    score_pre = max(score_dict_pre.values()) if score_dict_pre else 0

    set_cards = list(set(cards))
    if self_turn:
        for card in set_cards:
            if cards.count(card) == 4:
                record_op(game_config, "暗杠", [card] * 4, op_card=card, add_fan=True)
                info = game_config.opInfo[action_key([card] * 4)]
                info.recommended_op = True
                info.op_reason = (
                    f"【{info.op_card}】推荐操作：{info.op_name}{info.action_cards}\n"
                    "当前形成杠牌且杠牌能直接增加收益，因此优先推荐。"
                )
                return [card, card, card, card], False

        for suit in suits:
            if suit.count(suit[0]) == 3 and suit[0] in cards:
                record_op(game_config, "补杠", [suit[0]], op_card=suit[0], add_fan=True)
                info = game_config.opInfo[action_key([suit[0]])]
                info.recommended_op = True
                info.op_reason = (
                    f"【{info.op_card}】推荐操作：{info.op_name}{info.action_cards}\n"
                    "当前形成补杠且杠牌能直接增加收益，因此优先推荐。"
                )
                return suit + [suit[0]], False
    else:
        if cards.count(op_card) == 3 and not _has_same_tile_open_triplet_or_kong(suits, op_card):
            record_op(game_config, "明杠", [op_card] * 3, op_card=op_card, add_fan=True)
            info = game_config.opInfo[action_key([op_card] * 3)]
            info.recommended_op = True
            info.op_reason = (
                f"【{info.op_card}】推荐操作：{info.op_name}{info.action_cards}\n"
                "当前形成明杠且杠牌能直接增加收益，因此优先推荐。"
            )
            return [op_card, op_card, op_card, op_card], False

    op_sets = []
    if cards.count(op_card) >= 2 and not _has_same_tile_open_triplet_or_kong(suits, op_card):
        op_sets.append([op_card, op_card])
    else:
        if op_card < 0x30:
            rm_sets = [
                [op_card - 2, op_card - 1],
                [op_card - 1, op_card + 1],
                [op_card + 1, op_card + 2],
            ]
        elif op_card > 48:
            if op_card == 49:
                rm_sets = [[50, 51], [50, 52], [51, 52]]
            elif op_card == 50:
                rm_sets = [[49, 51], [49, 52], [51, 52]]
            elif op_card == 51:
                rm_sets = [[49, 50], [49, 52], [50, 52]]
            elif op_card == 52:
                rm_sets = [[49, 50], [49, 51], [50, 51]]
            elif op_card == 53:
                rm_sets = [[54, 55]]
            elif op_card == 54:
                rm_sets = [[53, 55]]
            elif op_card == 55:
                rm_sets = [[53, 54]]
            else:
                rm_sets = []
        else:
            rm_sets = []

        for op_set in rm_sets:
            if op_set[0] in cards and op_set[1] in cards:
                op_sets.append(op_set)

    evaluated_ops = []

    for op_set in op_sets:
        op_name = "吃" if op_set[0] != op_card else "碰"
        record_op(game_config, op_name, op_set, op_card=op_card, add_fan=False)

        cards_after = copy.copy(cards)
        cards_after.remove(op_set[0])
        cards_after.remove(op_set[1])
        suits_after = MJ.deepcopy(suits)
        suits_after.append(sorted(op_set + [op_card]))
        score_dict, _, after_xts = get_score_dict(
            cards=cards_after,
            suits=suits_after,
            king_card=hun,
            king_card_second=king_card_second,
            fei_king=0,
            padding=[],
            max_xts=min_xts_pre,
            update_explanation=False,
        )
        game_config.opInfo[action_key(op_set)].after_action_ting = after_xts
        if min(xts_list) < min(after_xts):
            continue
        if score_dict:
            evaluated_ops.append((op_set, max(score_dict.values())))

    if not evaluated_ops:
        for op_set in op_sets:
            op_analyze(game_config, action_key(op_set))
        return [], False

    best_op_set, max_score = max(
        evaluated_ops,
        key=lambda item: (item[1], _op_tiebreak(item[0])),
    )
    if max_score > score_pre * 1.05:
        game_config.opInfo[action_key(best_op_set)].recommended_op = True

    for op_set in op_sets:
        op_analyze(game_config, action_key(op_set))

    if max_score > score_pre * 1.05:
        return [op_card] + sorted(best_op_set), False
    return [], False


def action_key(action_cards):
    return ",".join(MJ.mapToName(card) for card in sorted(action_cards))


def record_op(
    game_config,
    op_name: str,
    action_cards,
    op_card,
    recommended: bool = False,
    add_fan: bool = True,
) -> None:
    key = action_key(action_cards)
    if key not in game_config.opInfo:
        game_config.opInfo[key] = OpInfo.OpInfo()

    info = game_config.opInfo[key]
    info.recommended_op = recommended
    info.is_add_fan = add_fan
    info.op_card = MJ.mapToName(op_card) if op_card is not None else ""
    info.action_cards = [MJ.mapToName(card) for card in action_cards]
    info.op_name = op_name
