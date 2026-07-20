import lib_MJ as MJ

HU_TYPE_NAMES = ["平胡", "七对", "十三烂"]


def _format_hu_type_xts(xts_list):
    return "、".join(
        f"{HU_TYPE_NAMES[index]}：{xts}"
        for index, xts in enumerate(xts_list)
    )


def _format_key_cards(cards_dict):
    if not cards_dict:
        return "暂无明显的关键进张"
    return "、".join(f"【{card}】" for card in cards_dict.keys())


def _tile_remaining_count(game_config, tile_name):
    try:
        tile = MJ.nameToMap(tile_name)
    except Exception:
        return None

    index = MJ.convert_hex2index(tile)
    if index is None or index < 0:
        return None

    left_num = getattr(game_config, "LEFT_NUM", None)
    if not left_num or index >= len(left_num):
        return None
    return left_num[index]


def _format_named_cards_with_counts(card_names, game_config):
    if not card_names:
        return "暂无明显的关键进张"

    formatted = []
    for name in card_names:
        remain = _tile_remaining_count(game_config, name)
        if remain is None:
            formatted.append(f"【{name}】")
        else:
            formatted.append(f"【{name}】（剩余{remain}张）")
    return "、".join(formatted)


def _format_named_card_lines_with_counts(card_names, game_config):
    if not card_names:
        return "  暂无可展示的进张方向。"

    lines = []
    for name in card_names:
        remain = _tile_remaining_count(game_config, name)
        if remain is None:
            lines.append(f"  {name}")
        else:
            lines.append(f"  {name}（剩余{remain}张）")
    return "\n".join(lines)


def _discard_tile_remaining(card_key, game_config):
    index = MJ.convert_hex2index(card_key)
    left_num = getattr(game_config, "LEFT_NUM", None)
    if index is None or index < 0 or not left_num or index >= len(left_num):
        return None
    return left_num[index]


def _floating_tile_safety_line(card_key, recommend_card, card_info, recommend_info, game_config):
    current_left = _discard_tile_remaining(card_key, game_config)
    recommend_left = _discard_tile_remaining(recommend_card, game_config)
    if current_left is None or recommend_left is None or current_left == recommend_left:
        return ""

    if current_left > recommend_left:
        return (
            f"再看这两张牌本身的场外剩余量，【{card_info.name}】还剩{current_left}张，"
            f"【{recommend_info.name}】还剩{recommend_left}张；在牌效接近时，"
            f"通常优先处理剩余更少的【{recommend_info.name}】，相对更不容易被外家继续利用。"
        )

    return (
        f"再看这两张牌本身的场外剩余量，【{card_info.name}】还剩{current_left}张，"
        f"【{recommend_info.name}】还剩{recommend_left}张；单看安全性，"
        f"【{card_info.name}】会略好一些。"
    )


def _route_cost(route, ignore_any):
    if ignore_any:
        return len(route) - route.count("任意牌")
    return len(route)


def _format_routes(groups, top_n=2, ignore_any=False):
    if not groups:
        return "暂无可展示的进张方向。"

    sorted_routes = sorted(
        groups,
        key=lambda group: (_route_cost(group, ignore_any), len(group), group),
    )
    return "\n".join("  " + "+".join(group) for group in sorted_routes[:top_n])


def _is_honor_tile(card_key):
    return (card_key & 0xF0) == 0x30


def _estimate_discard_xts(groups, ignore_any):
    if not groups:
        return None
    return min(_route_cost(group, ignore_any) for group in groups)


def _min_ting_info(ting_list):
    min_idx = ting_list.index(min(ting_list))
    return ting_list[min_idx], HU_TYPE_NAMES[min_idx], min_idx


def _describe_hu_type_changes(before, after):
    changes = []
    for index, name in enumerate(HU_TYPE_NAMES):
        if index in (1, 2) and before[index] != 14 and after[index] == 14:
            changes.append(f"{name}已不再满足胡牌规则")
            continue

        delta = before[index] - after[index]
        if delta > 0:
            changes.append(f"{name}更近了")
        elif delta < 0:
            changes.append(f"{name}变远了")
        else:
            changes.append(f"{name}基本不变")
    return "，".join(changes)


def _route_shift_summary(before, after):
    min_before, name_before, _ = _min_ting_info(before)
    min_after, name_after, _ = _min_ting_info(after)

    if min_after < min_before:
        if name_before == name_after:
            return f"这步操作直接缩短了当前主路线【{name_after}】的成牌距离。"
        return f"这步操作让主攻方向从【{name_before}】转向了更快的【{name_after}】。"

    if min_after == min_before:
        if name_before == name_after:
            return f"这步操作没有直接缩短向胡数，但保住了当前主路线【{name_after}】。"
        return f"这步操作没有直接缩短向胡数，但让主攻方向从【{name_before}】切换成了【{name_after}】。"

    return f"这步操作会让当前最快的成牌路线从【{name_before}】变慢，因此不划算。"


def _invalidated_hu_type_summary(before, after):
    invalidated = [
        HU_TYPE_NAMES[index]
        for index in (1, 2)
        if before[index] != 14 and after[index] == 14
    ]
    if not invalidated:
        return ""
    joined = "、".join(invalidated)
    return f"这次副露后，【{joined}】将不再满足对应牌型的胡牌规则，等于主动放弃这些路线。"


def _king_action_hint(game_config, info):
    king_names = {
        name
        for name in (game_config.commonInfo.king_card_first, game_config.commonInfo.king_card_second)
        if name
    }
    used_kings = [card for card in info.action_cards if card in king_names]
    if not used_kings:
        return ""

    used = "、".join(used_kings)
    return (
        f"这步操作里用到了精牌【{used}】。通常精牌更适合留在手里当活牌使用，"
        "除非收益非常明确，否则一般不轻易拿来吃碰。"
    )


def _op_restriction_hints(game_config, info):
    hints = []
    common_info = game_config.commonInfo
    king_names = [
        name for name in (common_info.king_card_first, common_info.king_card_second)
        if name
    ]

    if getattr(common_info, "has_open_meld", False):
        hints.append("当前已经有副露，门前清（南昌麻将中算`2`番）这条路线已经不存在。")
        if getattr(common_info, "hu_QD_ting", 14) == 14:
            hints.append("同时，已有副露后七对规则上也已经收口，不应再把“继续做七对”当作保留手牌的理由。")

    if king_names and info.op_card and info.op_card not in king_names:
        joined = "、".join(f"【{name}】" for name in king_names)
        hints.append(f"当前精牌只由翻精结果决定，现阶段的精牌是 {joined}；【{info.op_card}】本身不是精牌。")

    blocked_cards = getattr(common_info, "pass_peng_blocked_cards", [])
    if info.op_name == "碰" and info.op_card in blocked_cards:
        hints.append(f"当前还处在过碰过圈限制里，在你下次出牌前，规则上不能再碰【{info.op_card}】。")

    if getattr(common_info, "pass_hu_wait_draw", False):
        hints.append("当前仍处在过胡未解状态，必须先经历抓牌动作，规则上才应重新给胡牌提示。")

    if info.op_name == "吃" and info.op_card and MJ.nameToMap(info.op_card) >= 0x30:
        hints.append("南昌这套规则里字牌也允许吃牌，所以这步吃牌在规则上是成立的。")

    if getattr(common_info, "may_jingdiao", False):
        hints.append("如果这手仍想保留精吊方向，要记得精吊虽然可胡，但不能点炮胡。")

    return hints


def _op_style_hint(info, before, after):
    op_name = info.op_name
    before_ph, before_qd, before_ssl = before
    after_ph, after_qd, after_ssl = after

    if op_name == "吃":
        hints = ["吃牌会把手牌结构固定成顺子方向，更偏向平胡快手。"]
        hints.append("这等于主动把门前灵活整理，转成副露快手的打法。")
        if before_qd != 14 and after_qd == 14:
            hints.append("同时，副露后七对已不再满足胡牌规则，不能再按七对成牌。")
        elif after_qd > before_qd:
            hints.append("同时，副露后七对路线通常会被明显削弱。")
        if before_ssl != 14 and after_ssl == 14:
            hints.append("十三烂在副露后也不再满足胡牌规则，不能继续按十三烂成牌。")
        elif after_ssl > before_ssl:
            hints.append("十三烂这类需要散张骨架的路线也会因此更难继续保留。")
        return "".join(hints)

    if op_name == "碰":
        hints = ["碰牌会把结构固定成刻子，能提速时通常意味着当前更适合走副露快手。"]
        hints.append("这也是主动把门前灵活型转成副露快手的选择，不只是一手牌效变化。")
        if before_qd != 14 and after_qd == 14:
            hints.append("但这样做也意味着七对不再满足胡牌规则。")
        elif after_qd > before_qd:
            hints.append("但这样做往往也等于主动放弃七对路线。")
        if before_ssl != 14 and after_ssl == 14:
            hints.append("十三烂在副露后同样不再满足胡牌规则。")
        elif after_ssl > before_ssl:
            hints.append("对十三烂这种散张路线也会形成明显破坏。")
        return "".join(hints)

    if "杠" in op_name:
        return "杠牌除了可能补强牌势外，还自带额外收益，因此判断时会优先考虑。"

    return ""


def generate_peng_desc(card_info):
    cnt = card_info.penged_probability
    if cnt >= 2:
        return f"提示：打出【{card_info.name}】后，外部仍较容易利用这张牌，需要额外注意被碰的风险。"
    if cnt == 1:
        return f"提示：打出【{card_info.name}】后，外部继续利用这张牌的空间已经不大。"
    return f"提示：当前外部几乎没有【{card_info.name}】的利用空间，打出后被碰的风险较低。"


def _king_reasons(card_info, game_config=None):
    reasons = []
    if card_info.is_first_king_card:
        reasons.append(f"【{card_info.name}】是主精，可替代任意牌，本身就属于高价值结构牌。")
    if card_info.is_second_king_card:
        reasons.append(f"【{card_info.name}】是副精，可替代任意牌，本身就属于高价值结构牌。")
    if reasons:
        reasons.append("经验上常说：精牌在手是活牌，非大收益不轻动。")
        if game_config is not None and getattr(game_config.commonInfo, "may_jingdiao", False):
            reasons.append("如果后续能走到精吊，这张精牌还可以继续保留活用；南昌规则里精吊可胡，但不可点炮胡。")
    return reasons


def _closed_hu_type_lines(game_config, config):
    if config["xts_attr"] == "QD_xts":
        label = "七对"
    elif config["xts_attr"] == "SSL_xts":
        label = "十三烂"
    else:
        return []

    if not getattr(game_config.commonInfo, "has_open_meld", False):
        return []

    return [
        f"当前已有副露，{label}这条路线规则上已经收口，不能再按{label}成牌。",
        "经验上常说：副露一起，七对十三烂就收口。",
    ]


def _ph_structure_reasons(card_info, game_config, card_key):
    reasons = _king_reasons(card_info, game_config)
    if card_info.kz:
        reasons.append(f"【{card_info.name}】当前参与了刻子结构。")
    if card_info.sz:
        reasons.append(f"【{card_info.name}】当前参与了顺子结构。")
    if card_info.jiangs and not card_info.kz:
        reasons.append(f"【{card_info.name}】当前还能承担将牌作用。")
    if card_info.name in game_config.commonInfo.hu_PH_N2_dz:
        reasons.append(game_config.commonInfo.hu_PH_N2_dz[card_info.name])
    return reasons


def _qd_structure_reasons(card_info, game_config, card_key):
    reasons = _king_reasons(card_info, game_config)
    if card_info.jiangs:
        reasons.append(f"【{card_info.name}】当前已经承担对子角色。")
    return reasons


def _ssl_structure_reasons(card_info, game_config, card_key):
    reasons = _king_reasons(card_info, game_config)
    if card_key & 0xF0 == 0x30:
        reasons.append(f"【{card_info.name}】是字牌，通常是十三烂路线里不想轻易拆掉的骨架牌。")
    if card_info.ssl_cmb:
        reasons.append(f"【{card_info.name}】当前参与了十三烂骨架。")
    return reasons


HU_TYPE_CONFIG = {
    "PH": {
        "label": "平胡",
        "xts_attr": "PH_xts",
        "take_attr": "ph_take_cards",
        "routes_attr": "ph_take_cards_comb",
        "valid_attr": "ph_valid_cards_cnt",
        "discard_field": "PH_discard_description",
        "undiscard_field": "PH_undiscard_description",
        "ignore_any": True,
        "structure_fn": _ph_structure_reasons,
    },
    "QD": {
        "label": "七对",
        "xts_attr": "QD_xts",
        "take_attr": "qd_take_cards",
        "routes_attr": "qd_take_cards_comb",
        "valid_attr": "qd_valid_cards_cnt",
        "discard_field": "QD_discard_description",
        "undiscard_field": "QD_undiscard_description",
        "ignore_any": False,
        "structure_fn": _qd_structure_reasons,
    },
    "SSL": {
        "label": "十三烂",
        "xts_attr": "SSL_xts",
        "take_attr": "ssl_take_cards",
        "routes_attr": "ssl_take_cards_comb",
        "valid_attr": "ssl_valid_cards_cnt",
        "discard_field": "SSL_discard_description",
        "undiscard_field": "SSL_undiscard_description",
        "ignore_any": False,
        "structure_fn": _ssl_structure_reasons,
    },
}


def _write_card_message(card_info, config, is_recommended, lines, conclusion):
    header = f"手牌：【{card_info.name}】的{config['label']}相关决策信息："
    message = header + "\n" + "\n".join(lines + [f"决策结论：{conclusion}"])
    target_field = config["discard_field"] if is_recommended else config["undiscard_field"]
    setattr(card_info, target_field, message)


def _same_effect(current_xts, discard_xts, valid_cnt, route_total, current_score, rec_valid_cnt, rec_route_total, rec_score):
    if discard_xts != current_xts:
        return False
    if valid_cnt != rec_valid_cnt:
        return False
    if route_total != rec_route_total:
        return False
    return abs(current_score - rec_score) < 1e-9


def _globally_equivalent_choice(card_info, recommend_info, structure_reasons, recommend_structure_reasons, current_xts, discard_xts, current_score, recommend_score):
    if abs(current_score - recommend_score) >= 1e-9:
        return False
    if discard_xts is not None and discard_xts > current_xts:
        return False
    if structure_reasons or recommend_structure_reasons:
        return False
    return True


def _prefer_effectively_same_choice(structure_reasons, recommend_structure_reasons, current_xts, discard_xts, current_score, recommend_score):
    if structure_reasons or recommend_structure_reasons:
        return False
    if discard_xts is not None and discard_xts > current_xts:
        return False
    if current_score in (float("-inf"), float("inf")) or recommend_score in (float("-inf"), float("inf")):
        return False
    score_gap = abs(recommend_score - current_score)
    score_base = max(abs(recommend_score), abs(current_score), 1.0)
    return score_gap / score_base <= 0.08


def _discard_meld_context_lines(card_key, recommend_card, card_info, recommend_info, game_config):
    lines = []
    has_open_meld = bool(game_config.commonInfo.suits)
    current_is_honor = _is_honor_tile(card_key)
    recommend_is_honor = _is_honor_tile(recommend_card)

    if has_open_meld:
        lines.append("当前场上已经出现副露信息，这一步弃牌也要考虑后续还能不能顺着现有结构继续吃碰提速。")
    else:
        lines.append("当前还保留着门前手的伸缩空间，这一步弃牌除了看眼前牌效，也要看后续是否还方便根据场况转入吃碰。")

    if recommend_is_honor and not current_is_honor:
        lines.append(
            f"先打【{recommend_info.name}】更像是在清理暂时游离的字牌，"
            f"把【{card_info.name}】这类仍可能继续和数牌结构衔接的牌先留在手里，"
            "后续不论继续门前整理，还是临时改走副露快手，都更容易顺势调整。"
        )
        return lines

    if current_is_honor and not recommend_is_honor:
        lines.append(
            f"系统这一步没有把【{card_info.name}】放在最先处理的位置，"
            f"更像是想先整理会牵动数牌衔接的部分；这样后续无论继续门前推进，"
            "还是根据场况决定要不要吃碰，判断都会更集中。"
        )
        return lines

    if card_info.penged_probability > recommend_info.penged_probability:
        lines.append(
            f"另外从副露互动看，打出【{card_info.name}】更容易给外家留下碰牌空间；"
            f"先处理【{recommend_info.name}】会更稳一些。"
        )
        return lines

    lines.append(
        f"如果只看这一手，两张牌都不算明显的结构牌；真正拉开差异的是，"
        f"先打【{recommend_info.name}】更不容易让后续的整理与吃碰取舍彼此冲突。"
    )
    return lines


def _floating_tile_koujue(card_info, recommend_info):
    return (
        "经验上常说：先丢浮牌后拆搭，孤张孤字都能打。"
        f"像【{card_info.name}】和【{recommend_info.name}】这种暂时不压主结构的牌，"
        "处理先后通常差别不大。"
    )


def _find_near_equal_safety_reference(recommend_card, game_config, score_dict, config):
    recommend_info = game_config.cardInfo.get(recommend_card)
    if recommend_info is None:
        return None

    current_xts = getattr(game_config, config["xts_attr"])
    recommend_score = score_dict.get(recommend_card, float("-inf"))
    if recommend_score in (float("-inf"), float("inf")):
        return None

    recommend_structure = config["structure_fn"](recommend_info, game_config, recommend_card)
    if recommend_structure:
        return None

    candidates = []
    for card_key, info in (game_config.cardInfo or {}).items():
        if card_key == recommend_card:
            continue
        structure_reasons = config["structure_fn"](info, game_config, card_key)
        if structure_reasons:
            continue

        routes = getattr(info, config["routes_attr"])
        discard_xts = _estimate_discard_xts(routes, config["ignore_any"])
        if discard_xts is not None and discard_xts > current_xts:
            continue

        current_score = score_dict.get(card_key, float("-inf"))
        if current_score in (float("-inf"), float("inf")):
            continue
        score_gap = abs(recommend_score - current_score)
        score_base = max(abs(recommend_score), abs(current_score), 1.0)
        if score_gap / score_base > 0.08:
            continue

        current_left = _discard_tile_remaining(card_key, game_config)
        recommend_left = _discard_tile_remaining(recommend_card, game_config)
        if current_left is None or recommend_left is None or current_left <= recommend_left:
            continue
        candidates.append((current_left - recommend_left, current_left, card_key))

    if not candidates:
        return None
    candidates.sort(reverse=True)
    return candidates[0][2]


def _prefer_koujue_equivalent_choice(
    structure_reasons,
    recommend_structure_reasons,
    current_xts,
    discard_xts,
    current_score,
    recommend_score,
    valid_cnt,
    recommend_valid_cnt,
    route_total,
    recommend_route_total,
    card_key,
    recommend_card,
):
    if structure_reasons or recommend_structure_reasons:
        return False
    if discard_xts is not None and discard_xts > current_xts:
        return False
    if current_score in (float("-inf"), float("inf")) or recommend_score in (float("-inf"), float("inf")):
        return False

    score_gap = abs(recommend_score - current_score)
    score_base = max(abs(recommend_score), abs(current_score), 1.0)
    valid_gap = abs(recommend_valid_cnt - valid_cnt)
    route_gap = abs(recommend_route_total - route_total)

    if score_gap / score_base <= 0.18 and valid_gap <= 2 and route_gap <= 1:
        return True

    if _is_honor_tile(card_key) != _is_honor_tile(recommend_card):
        return score_gap / score_base <= 0.25 and valid_gap <= 3 and route_gap <= 1

    return False


def _analyze_discard(card_key, recommend_card, game_config, score_dict, config):
    card_info = game_config.cardInfo[card_key]
    recommend_info = game_config.cardInfo[recommend_card]
    card_info.is_recommended = card_key == recommend_card

    current_xts = getattr(game_config, config["xts_attr"])
    routes = getattr(card_info, config["routes_attr"])
    take_cards = getattr(card_info, config["take_attr"])
    valid_cnt = getattr(card_info, config["valid_attr"])

    recommend_routes = getattr(recommend_info, config["routes_attr"])
    recommend_take_cards = getattr(recommend_info, config["take_attr"])
    recommend_valid_cnt = getattr(recommend_info, config["valid_attr"])

    structure_reasons = config["structure_fn"](card_info, game_config, card_key)
    recommend_structure_reasons = config["structure_fn"](recommend_info, game_config, recommend_card)
    route_total = len(routes)
    recommend_route_total = len(recommend_routes)
    affected_routes = [route for route in routes if card_info.name in route]
    discard_xts = _estimate_discard_xts(routes, config["ignore_any"])
    current_score = score_dict.get(card_key, float("-inf"))
    recommend_score = score_dict.get(recommend_card, float("-inf"))
    closed_hu_type_lines = _closed_hu_type_lines(game_config, config)

    if current_xts == 14 and closed_hu_type_lines:
        lines = closed_hu_type_lines[:]
        if card_info.is_first_king_card or card_info.is_second_king_card:
            lines.extend(_king_reasons(card_info, game_config))
        conclusion = "这条路线当前只作规则参考，实际取舍应回到仍然成立的做牌方向。"
        _write_card_message(card_info, config, card_key == recommend_card, lines, conclusion)
        return

    if current_xts == 0:
        lines = ["当前这条路线已经达到向胡数 0，可以直接胡牌，无需继续调整。"]
        conclusion = "这条路线已经成型，优先考虑直接胡牌。"
        _write_card_message(card_info, config, True, lines, conclusion)
        setattr(card_info, config["undiscard_field"], getattr(card_info, config["discard_field"]))
        return

    if route_total == 0:
        lines = [f"当前主看{config['label']}路线时，【{card_info.name}】并不承担明显的核心进张任务。"]
        if structure_reasons:
            lines.extend(structure_reasons)
            conclusion = f"如果当前主攻{config['label']}，不建议轻易打出【{card_info.name}】。"
        elif card_key == recommend_card:
            conclusion = f"如果当前主攻{config['label']}，打出【{card_info.name}】不会明显伤到这条路线。"
        else:
            conclusion = f"单看{config['label']}路线，打出【{card_info.name}】不会直接伤到核心结构。"
        _write_card_message(card_info, config, card_key == recommend_card, lines, conclusion)
        return

    if card_key != recommend_card:
        lines = [f"当前从{config['label']}角度看，【{card_info.name}】并不是更优的舍牌。"]

        if structure_reasons:
            lines.extend(structure_reasons)

        if _globally_equivalent_choice(
            card_info,
            recommend_info,
            structure_reasons,
            recommend_structure_reasons,
            current_xts,
            discard_xts,
            current_score,
            recommend_score,
        ):
            lines = [
                f"从整体牌形看，打出【{card_info.name}】与打出【{recommend_info.name}】的整体效果可以按一致处理。",
                "这两张牌当前都更像是边缘浮牌，不会直接破坏已经成型的核心结构。",
                "这不需要理解成两者在平胡、七对或其他路线里存在实质差别，只是系统默认先展示了它。",
            ]
            safety_line = _floating_tile_safety_line(card_key, recommend_card, card_info, recommend_info, game_config)
            if safety_line:
                lines.append(safety_line)
            lines.append(_floating_tile_koujue(card_info, recommend_info))
            conclusion = (
                f"【{card_info.name}】可以视为和【{recommend_info.name}】效果一致的并列备选。"
            )
            _write_card_message(card_info, config, False, lines, conclusion)
            return

        if _prefer_effectively_same_choice(
            structure_reasons,
            recommend_structure_reasons,
            current_xts,
            discard_xts,
            current_score,
            recommend_score,
        ):
            lines = [
                f"从当前牌形看，【{card_info.name}】和【{recommend_info.name}】都属于暂时没有明显结构负担的边缘浮牌。",
                f"若只看纯牌效，打出【{card_info.name}】与打出【{recommend_info.name}】的整体效果基本一致。",
            ]
            safety_line = _floating_tile_safety_line(card_key, recommend_card, card_info, recommend_info, game_config)
            if safety_line:
                lines.append(safety_line)
            lines.append(_floating_tile_koujue(card_info, recommend_info))
            conclusion = (
                f"【{card_info.name}】可以视为和【{recommend_info.name}】等效的替代选择。"
            )
            _write_card_message(card_info, config, False, lines, conclusion)
            return

        if _prefer_koujue_equivalent_choice(
            structure_reasons,
            recommend_structure_reasons,
            current_xts,
            discard_xts,
            current_score,
            recommend_score,
            valid_cnt,
            recommend_valid_cnt,
            route_total,
            recommend_route_total,
            card_key,
            recommend_card,
        ):
            lines = [
                f"当前主看{config['label']}时，【{card_info.name}】和【{recommend_info.name}】都还是可以处理的浮牌。",
                "如果只在这两张之间取舍，更像是出牌顺序上的选择，不是牌形质量上的明显高低。",
            ]
            safety_line = _floating_tile_safety_line(card_key, recommend_card, card_info, recommend_info, game_config)
            if safety_line:
                lines.append(safety_line)
            lines.append(_floating_tile_koujue(card_info, recommend_info))
            conclusion = (
                f"【{card_info.name}】和【{recommend_info.name}】可以按效果接近来理解，"
                f"系统这次只是默认先展示了【{recommend_info.name}】。"
            )
            _write_card_message(card_info, config, False, lines, conclusion)
            return

        if discard_xts is not None and discard_xts > current_xts:
            lines.append(f"打出【{card_info.name}】后，会让这条路线离胡牌更远。")
            if affected_routes:
                lines.append("它还会直接伤到当前已有的进张方向，例如：")
                lines.append(_format_routes(affected_routes, ignore_any=config["ignore_any"]))
            conclusion = f"如果当前主攻{config['label']}，不建议打出【{card_info.name}】。"
            _write_card_message(card_info, config, False, lines, conclusion)
            return

        if affected_routes:
            lines.append("虽然打出后不会立刻让离胡更远，但会削弱当前已经形成的进张连贯性。")
            lines.append("受影响的进张方向例如：")
            lines.append(_format_routes(affected_routes, ignore_any=config["ignore_any"]))
            conclusion = (
                f"如果当前主攻{config['label']}，更稳妥的做法是保留【{card_info.name}】，"
                "避免把现有的进张节奏拆散。"
            )
            _write_card_message(card_info, config, False, lines, conclusion)
            return

        if recommend_valid_cnt > valid_cnt:
            lines.append(f"如果先打【{card_info.name}】，后续整理会更容易被收窄到少数几种走法。")
            lines.extend(_discard_meld_context_lines(card_key, recommend_card, card_info, recommend_info, game_config))
            conclusion = (
                f"如果当前主攻{config['label']}，系统仍优先推荐打出【{recommend_info.name}】，"
                "因为这样更像是在先清理不影响主结构的浮牌，后面无论继续门前推进还是转入副露，取舍都会更顺。"
            )
            _write_card_message(card_info, config, False, lines, conclusion)
            return

        if _same_effect(
            current_xts,
            discard_xts,
            valid_cnt,
            route_total,
            current_score,
            recommend_valid_cnt,
            recommend_route_total,
            recommend_score,
        ):
            lines.append(f"从{config['label']}路线看，打出【{card_info.name}】与打出【{recommend_info.name}】整体效果一致。")
            lines.append("两者在这条路线里的处理次序没有实质差别。")
            lines.append(_floating_tile_koujue(card_info, recommend_info))
            conclusion = "这张牌可以视为和推荐牌等效的备选。"
            _write_card_message(card_info, config, False, lines, conclusion)
            return

        lines.extend(_discard_meld_context_lines(card_key, recommend_card, card_info, recommend_info, game_config))
        conclusion = (
            f"如果当前主攻{config['label']}，系统仍优先推荐打出【{recommend_info.name}】，"
            "因为这样更像是在先清理不影响后续取舍的浮牌，留下来的结构也更方便继续整理或转入副露。"
        )
        _write_card_message(card_info, config, False, lines, conclusion)
        return

    lines = [f"当前从{config['label']}角度看，【{card_info.name}】是更合适的舍牌。"]
    if structure_reasons:
        lines.append("虽然这张牌也带有一定结构价值，但综合比较后，仍然是当前更应该先处理的一张。")
        lines.extend(structure_reasons)
    safety_reference = _find_near_equal_safety_reference(card_key, game_config, score_dict, config)
    if safety_reference is not None:
        reference_info = game_config.cardInfo[safety_reference]
        current_left = _discard_tile_remaining(card_key, game_config)
        reference_left = _discard_tile_remaining(safety_reference, game_config)
        if current_left is not None and reference_left is not None:
            lines.append(
                f"另外和【{reference_info.name}】相比，【{card_info.name}】当前场外仅剩{current_left}张，"
                f"而【{reference_info.name}】还剩{reference_left}张；在牌效接近时，"
                f"先处理【{card_info.name}】通常更不容易被外家继续利用。"
            )
    exact_ting_tiles = []
    if config["label"] == "平胡" and current_xts == 1:
        exact_ting_tiles = getattr(game_config.commonInfo, "ph_exact_ting_tiles", [])

    if exact_ting_tiles:
        lines.append(
            f"打出后会直接进入平胡一手听牌，真实听口为：{_format_named_cards_with_counts(exact_ting_tiles, game_config)}"
        )
        lines.append("对应听口及场外推测剩余张数为：")
        lines.append(_format_named_card_lines_with_counts(exact_ting_tiles, game_config))
    else:
        if recommend_take_cards:
            lines.append(f"打出后更容易延续的进张主要集中在：{_format_key_cards(recommend_take_cards)}")
        if recommend_routes:
            lines.append("保留下来的代表性进张方向例如：")
            lines.append(_format_routes(recommend_routes, ignore_any=config["ignore_any"]))
    conclusion = (
        f"如果当前主攻{config['label']}，推荐打出【{card_info.name}】，"
        "这样更容易保留当前更顺的成牌思路。"
    )
    _write_card_message(card_info, config, True, lines, conclusion)


def ph_analyze_discard(card_key, recommend_card, game_config, score_dict):
    _analyze_discard(card_key, recommend_card, game_config, score_dict, HU_TYPE_CONFIG["PH"])


def ssl_analyze_discard(card_key, recommend_card, game_config, score_dict):
    _analyze_discard(card_key, recommend_card, game_config, score_dict, HU_TYPE_CONFIG["SSL"])


def qd_analyze_discard(card_key, recommend_card, game_config, score_dict):
    _analyze_discard(card_key, recommend_card, game_config, score_dict, HU_TYPE_CONFIG["QD"])


def op_analyze(game_config, action_key):
    info = game_config.opInfo[action_key]
    before = game_config.commonInfo.before_action_ting
    after = info.after_action_ting
    min_before, name_before, _ = _min_ting_info(before)
    min_after, name_after, _ = _min_ting_info(after)
    delta = min_before - min_after
    route_summary = _route_shift_summary(before, after)
    type_change_summary = _describe_hu_type_changes(before, after)
    invalidated_summary = _invalidated_hu_type_summary(before, after)
    king_hint = _king_action_hint(game_config, info)
    style_hint = _op_style_hint(info, before, after)
    restriction_hints = _op_restriction_hints(game_config, info)

    if info.recommended_op:
        if "杠" in info.op_name:
            if min(before) == 0:
                ready_list = [HU_TYPE_NAMES[index] for index, value in enumerate(before) if value == 0]
                ready_str = "、".join(ready_list)
                info.op_reason = (
                    f"【{info.op_card}】推荐操作：{info.op_name}{info.action_cards}\n"
                    f"当前各胡牌路线的向胡数为：{_format_hu_type_xts(before)}。\n"
                    f"当前 {ready_str} 已经可以直接胡牌。\n"
                    "如果想追求杠上的额外收益，可以选择杠；如果想稳妥收官，也可以直接胡牌。"
                )
                return

            lines = [
                f"【{info.op_card}】推荐操作：{info.op_name}{info.action_cards}",
                f"当前各胡牌路线的向胡数为：{_format_hu_type_xts(before)}。",
            ]
            if king_hint:
                lines.append(king_hint)
            if restriction_hints:
                lines.extend(restriction_hints)
            if style_hint:
                lines.append(style_hint)
            lines.append("当前杠牌能直接增加收益，因此优先推荐。")
            info.op_reason = "\n".join(lines)
            return

        lines = [
            f"当前对手已经打出【{info.op_card}】，系统推荐执行 `{info.op_name}`{info.action_cards}。",
            f"操作前各胡牌路线的向胡数为：{_format_hu_type_xts(before)}。",
            f"操作后各胡牌路线的向胡数为：{_format_hu_type_xts(after)}。",
            route_summary,
            f"具体来看：{type_change_summary}。",
        ]
        if invalidated_summary:
            lines.append(invalidated_summary)
        if king_hint:
            lines.append(king_hint)
        if restriction_hints:
            lines.extend(restriction_hints)
        if style_hint:
            lines.append(style_hint)
        if delta > 0:
            lines.append("这次操作能直接加快成牌，因此值得优先考虑。")
        elif delta == 0:
            lines.append("这次操作虽然不会立刻更接近胡牌，但能让后续结构更集中、发展更顺。")
        else:
            lines.append("虽然某些路线会被牺牲，但综合比较后，这一步仍然优于放弃操作。")
        info.op_reason = "\n".join(lines + ["决策结论：这次操作能换来更好的整体牌势，可以优先执行。"])
        info.unop_reason = ""
        return

    lines = [
        f"当前对手已经打出【{info.op_card}】，系统不推荐执行 `{info.op_name}`{info.action_cards}。",
        f"操作前各胡牌路线的向胡数为：{_format_hu_type_xts(before)}。",
        f"操作后各胡牌路线的向胡数为：{_format_hu_type_xts(after)}。",
        route_summary,
        f"具体来看：{type_change_summary}。",
    ]
    if invalidated_summary:
        lines.append(invalidated_summary)
    if king_hint:
        lines.append(king_hint)
    if restriction_hints:
        lines.extend(restriction_hints)
    if style_hint:
        lines.append(style_hint)
    if delta < 0:
        lines.append("这次操作会让当前最快的成牌路线变慢，属于典型的得不偿失。")
    elif delta == 0:
        lines.append("这次操作不会明显改善当前牌势，反而可能把原本保留的变化空间提前锁死。")
    else:
        lines.append("虽然这次操作也有局部收益，但综合效果仍不如当前更优选择。")
    info.unop_reason = "\n".join(lines + ["决策结论：当前不建议执行这次操作，保留手牌弹性会更好。"])
    info.op_reason = ""
