import unittest

import lib_MJ as MJ
from GameConfig import GameConfig
from LogicGenertaor import op_analyze, ph_analyze_discard, qd_analyze_discard, ssl_analyze_discard
from rule_recommendation import _build_common_info, _select_recommend_card, game_config as runtime_game_config
from rule_recommendation import recommend_card, recommend_op
from utils import CardInfo, CommonInfo, OpInfo


class LogicGeneratorTestCase(unittest.TestCase):
    def setUp(self):
        self.game_config = GameConfig()
        self.game_config.reset_runtime_state()
        self.game_config.commonInfo = CommonInfo.CommonInfo()
        self.game_config.cardInfo = {}

    def _card(self, key, name):
        info = CardInfo.CardInfo(name)
        self.game_config.cardInfo[key] = info
        return info

    def test_ssl_xts_zero_writes_ssl_fields(self):
        self.game_config.SSL_xts = 0
        card = self._card(1, "一万")

        ssl_analyze_discard(1, 1, self.game_config, {1: 1.0})

        self.assertTrue(card.SSL_discard_description)
        self.assertEqual(card.QD_discard_description, "")
        self.assertEqual(card.SSL_undiscard_description, card.SSL_discard_description)

    def test_qd_uses_qd_routes_instead_of_ph_routes(self):
        self.game_config.QD_xts = 1
        self.game_config.commonInfo.hu_QD_taking_cards = {"一万": 1, "九万": 2}

        current = self._card(1, "一万")
        current.qd_take_cards_comb = [["一万", "九万"]]
        current.qd_take_cards = {"一万": 1, "九万": 2}
        current.qd_valid_cards_cnt = 3
        current.ph_take_cards_comb = []

        recommend = self._card(2, "二万")
        recommend.qd_take_cards_comb = [["二万"]]
        recommend.qd_take_cards = {"二万": 2}
        recommend.qd_valid_cards_cnt = 2

        qd_analyze_discard(1, 2, self.game_config, {1: 1.0, 2: 2.0})

        self.assertIn("九万", current.QD_undiscard_description)
        self.assertIn("进张方向", current.QD_undiscard_description)

    def test_same_effect_reports_equivalent(self):
        self.game_config.PH_xts = 1
        self.game_config.commonInfo.hu_PH_taking_cards = {"九万": 2, "八万": 2}

        current = self._card(1, "一万")
        current.ph_take_cards_comb = [["九万"]]
        current.ph_take_cards = {"九万": 2}
        current.ph_valid_cards_cnt = 2

        recommend = self._card(2, "二万")
        recommend.ph_take_cards_comb = [["八万"]]
        recommend.ph_take_cards = {"八万": 2}
        recommend.ph_valid_cards_cnt = 2

        ph_analyze_discard(1, 2, self.game_config, {1: 10.0, 2: 10.0})

        self.assertIn("效果一致", current.PH_undiscard_description)

    def test_global_equal_score_prefers_equivalent_explanation(self):
        self.game_config.QD_xts = 3
        self.game_config.commonInfo.hu_QD_taking_cards = {"二筒": 2}

        current = self._card(34, "二筒")
        current.qd_take_cards_comb = [["三筒"]]
        current.qd_take_cards = {"三筒": 2}
        current.qd_valid_cards_cnt = 2

        recommend = self._card(55, "白板")
        recommend.qd_take_cards_comb = []
        recommend.qd_take_cards = {}
        recommend.qd_valid_cards_cnt = 0

        qd_analyze_discard(34, 55, self.game_config, {34: 10.0, 55: 10.0})

        self.assertIn("效果一致", current.QD_undiscard_description)
        self.assertIn("并列备选", current.QD_undiscard_description)
        self.assertIn("默认先展示", current.QD_undiscard_description)
        self.assertIn("先丢浮牌后拆搭", current.QD_undiscard_description)
        self.assertNotIn("更占优", current.QD_undiscard_description)
    def test_near_equal_floating_tiles_report_same_effect(self):
        self.game_config.QD_xts = 3

        current = self._card(34, "二筒")
        current.qd_take_cards_comb = [["三筒"]]
        current.qd_take_cards = {"三筒": 2}
        current.qd_valid_cards_cnt = 2

        recommend = self._card(55, "白板")
        recommend.qd_take_cards_comb = []
        recommend.qd_take_cards = {}
        recommend.qd_valid_cards_cnt = 0

        qd_analyze_discard(34, 55, self.game_config, {34: 9.6, 55: 10.0})

        self.assertIn("整体效果基本一致", current.QD_undiscard_description)
        self.assertIn("等效的替代选择", current.QD_undiscard_description)
        self.assertIn("默认先展示", current.QD_undiscard_description)
        self.assertIn("先丢浮牌后拆搭", current.QD_undiscard_description)
        self.assertNotIn("更优", current.QD_undiscard_description)
        self.assertNotIn("略微优先", current.QD_undiscard_description)

    def test_near_equal_floating_tiles_mentions_safety_when_remaining_counts_differ(self):
        self.game_config.QD_xts = 3
        self.game_config.LEFT_NUM[MJ.convert_hex2index(34)] = 4
        self.game_config.LEFT_NUM[MJ.convert_hex2index(55)] = 1

        current = self._card(34, "二筒")
        current.qd_take_cards_comb = [["三筒"]]
        current.qd_take_cards = {"三筒": 2}
        current.qd_valid_cards_cnt = 2

        recommend = self._card(55, "白板")
        recommend.qd_take_cards_comb = []
        recommend.qd_take_cards = {}
        recommend.qd_valid_cards_cnt = 0

        qd_analyze_discard(34, 55, self.game_config, {34: 9.6, 55: 10.0})

        self.assertIn("场外剩余量", current.QD_undiscard_description)
        self.assertIn("【二筒】还剩4张", current.QD_undiscard_description)
        self.assertIn("【白板】还剩1张", current.QD_undiscard_description)
        self.assertIn("优先处理剩余更少的【白板】", current.QD_undiscard_description)

    def test_king_card_prompt_is_preserved(self):
        self.game_config.QD_xts = 1
        self.game_config.commonInfo.hu_QD_taking_cards = {"九万": 2}

        card = self._card(1, "一万")
        card.is_first_king_card = True
        card.qd_take_cards_comb = [["九万"]]
        card.qd_take_cards = {"九万": 2}
        card.qd_valid_cards_cnt = 2

        qd_analyze_discard(1, 1, self.game_config, {1: 5.0})

        self.assertIn("精", card.QD_discard_description)

    def test_non_recommended_card_reports_xts_increase(self):
        self.game_config.PH_xts = 1
        self.game_config.commonInfo.hu_PH_taking_cards = {"二万": 2, "三万": 2}

        current = self._card(1, "一万")
        current.ph_take_cards_comb = [["二万", "三万"]]
        current.ph_take_cards = {"二万": 2, "三万": 2}
        current.ph_valid_cards_cnt = 4

        recommend = self._card(2, "四万")
        recommend.ph_take_cards_comb = [["五万"]]
        recommend.ph_take_cards = {"五万": 3}
        recommend.ph_valid_cards_cnt = 3

        ph_analyze_discard(1, 2, self.game_config, {1: 1.0, 2: 2.0})

        self.assertIn("离胡牌更远", current.PH_undiscard_description)

    def test_qd_discard_reason_marks_rule_closed_after_open_meld(self):
        self.game_config.QD_xts = 14
        self.game_config.commonInfo.has_open_meld = True

        card = self._card(1, "一万")
        qd_analyze_discard(1, 1, self.game_config, {1: 1.0})

        self.assertIn("规则上已经收口", card.QD_discard_description)
        self.assertIn("七对十三烂就收口", card.QD_discard_description)

    def test_op_reason_marks_invalid_hu_types_after_meld(self):
        self.game_config.commonInfo.before_action_ting = [3, 2, 9]
        self.game_config.opInfo = {
            "四筒,五筒": OpInfo.OpInfo(
                recommended_op=False,
                op_name="吃",
                op_card="三筒",
                action_cards=["四筒", "五筒"],
                after_action_ting=[3, 14, 14],
            )
        }

        op_analyze(self.game_config, "四筒,五筒")

        reason = self.game_config.opInfo["四筒,五筒"].unop_reason
        self.assertIn("不再满足对应牌型的胡牌规则", reason)
        self.assertIn("不能再按七对成牌", reason)
        self.assertIn("不能继续按十三烂成牌", reason)

    def test_op_reason_mentions_king_cards_in_meld(self):
        self.game_config.commonInfo.before_action_ting = [3, 2, 9]
        self.game_config.commonInfo.king_card_first = "四筒"
        self.game_config.opInfo = {
            "四筒,五筒": OpInfo.OpInfo(
                recommended_op=False,
                op_name="吃",
                op_card="三筒",
                action_cards=["四筒", "五筒"],
                after_action_ting=[3, 14, 14],
            )
        }

        op_analyze(self.game_config, "四筒,五筒")

        reason = self.game_config.opInfo["四筒,五筒"].unop_reason
        self.assertIn("用到了精牌", reason)
        self.assertIn("一般不轻易拿来吃碰", reason)

    def test_op_reason_mentions_pass_restrictions(self):
        self.game_config.commonInfo.before_action_ting = [2, 5, 14]
        self.game_config.commonInfo.pass_peng_blocked_cards = ["三筒"]
        self.game_config.commonInfo.pass_hu_wait_draw = True
        self.game_config.opInfo = {
            "三筒,三筒": OpInfo.OpInfo(
                recommended_op=False,
                op_name="碰",
                op_card="三筒",
                action_cards=["三筒", "三筒"],
                after_action_ting=[2, 14, 14],
            )
        }

        op_analyze(self.game_config, "三筒,三筒")

        reason = self.game_config.opInfo["三筒,三筒"].unop_reason
        self.assertIn("过碰过圈限制", reason)
        self.assertIn("过胡未解状态", reason)

    def test_op_reason_blocks_menqing_qidui_and_fake_king_claims_after_open_meld(self):
        self.game_config.commonInfo.before_action_ting = [2, 14, 14]
        self.game_config.commonInfo.has_open_meld = True
        self.game_config.commonInfo.hu_QD_ting = 14
        self.game_config.commonInfo.king_card_first = "六条"
        self.game_config.commonInfo.king_card_second = "七条"
        self.game_config.opInfo = {
            "七万,七万": OpInfo.OpInfo(
                recommended_op=False,
                op_name="碰",
                op_card="七万",
                action_cards=["七万", "七万"],
                after_action_ting=[2, 14, 14],
            )
        }

        op_analyze(self.game_config, "七万,七万")

        reason = self.game_config.opInfo["七万,七万"].unop_reason
        self.assertIn("门前清（南昌麻将中算`2`番）这条路线已经不存在", reason)
        self.assertIn("继续做七对", reason)
        self.assertIn("【七万】本身不是精牌", reason)

    def test_pairs_are_collected_from_hand_even_with_open_melds(self):
        recommend_card(
            cards=[3, 5, 5, 7, 7, 18, 18, 20, 22, 22, 39],
            suits=[[35, 36, 37]],
            discards=[[], [], [], []],
            discards_op=[[], [], [], []],
            remain_num=80,
            hun=36,
            king_card_second=37,
        )

        self.assertIn(["五万", "五万"], runtime_game_config.commonInfo.hands_dz)
        self.assertIn(["七万", "七万"], runtime_game_config.commonInfo.hands_dz)
        self.assertIn(["二条", "二条"], runtime_game_config.commonInfo.hands_dz)
        self.assertIn(["六条", "六条"], runtime_game_config.commonInfo.hands_dz)

    def test_single_king_tile_is_collected_as_flexible_pair(self):
        recommend_card(
            cards=[50, 1, 1, 1, 19, 19, 21, 22, 24, 33, 33, 39, 41, 22],
            suits=[],
            discards=[[], [], [], []],
            discards_op=[[], [], [], []],
            remain_num=80,
            hun=49,
            king_card_second=50,
        )

        self.assertIn(["南风", "任意手牌"], runtime_game_config.commonInfo.hands_dz)
        self.assertIn(["一万", "一万"], runtime_game_config.commonInfo.hands_dz)
        self.assertIn(["三条", "三条"], runtime_game_config.commonInfo.hands_dz)
        self.assertIn(["六条", "六条"], runtime_game_config.commonInfo.hands_dz)
        self.assertIn(["一筒", "一筒"], runtime_game_config.commonInfo.hands_dz)

    def test_triplets_and_sequences_are_collected_from_hand(self):
        recommend_card(
            cards=[3, 4, 5, 5, 5, 7, 7, 20, 21, 41, 50],
            suits=[[18, 19, 20]],
            discards=[[], [], [], []],
            discards_op=[[], [], [], []],
            remain_num=80,
            hun=22,
            king_card_second=23,
        )

        self.assertIn(["五万", "五万", "五万"], runtime_game_config.commonInfo.hands_kz)
        self.assertIn(["三万", "四万", "五万"], runtime_game_config.commonInfo.hands_sz)
        self.assertIn("hands_kz=", repr(runtime_game_config.commonInfo))
        self.assertIn("hands_sz=", repr(runtime_game_config.commonInfo))

    def test_recommended_hu_type_reason_mentions_open_meld_rule_closure(self):
        recommend_card(
            cards=[3, 5, 5, 7, 7, 18, 18, 20, 22, 22, 39],
            suits=[[35, 36, 37]],
            discards=[[], [], [], []],
            discards_op=[[], [], [], []],
            remain_num=80,
            hun=36,
            king_card_second=37,
        )

        reason = runtime_game_config.commonInfo.recommended_hu_type_reason
        self.assertIn("规则上不能再按七对成牌", reason)
        self.assertIn("规则上不能再按十三烂成牌", reason)

    def test_common_info_marks_meld_types_correctly(self):
        info = _build_common_info(
            cards=[],
            suits=[[35, 36, 37], [23, 23, 23], [53, 53, 53, 53]],
            discards=[[], [], [], []],
            hun=36,
            king_card_second=37,
        )

        self.assertIn("（顺子）", info.suits_detail[0])
        self.assertIn("（刻子）", info.suits_detail[1])
        self.assertIn("（杠子）", info.suits_detail[2])

    def test_meld_guard_summary_marks_sequence_not_triplet(self):
        recommend_card(
            cards=[3, 4, 5, 5, 5, 7, 7, 20, 21, 25, 50],
            suits=[[18, 19, 20]],
            discards=[[], [], [], []],
            discards_op=[[], [], [], []],
            remain_num=80,
            hun=22,
            king_card_second=23,
        )

        self.assertIn("【二条、三条、四条】（顺子）", runtime_game_config.commonInfo.suits_detail[0])
        self.assertIn("当前副露 【二条、三条、四条】 是顺子，不是刻子，更不是杠子", runtime_game_config.commonInfo.meld_type_guard_summary)
        self.assertIn("当前副露 【二条、三条、四条】 是顺子，不是刻子，更不是杠子", runtime_game_config.commonInfo.hand_structure_summary)

    def test_ph_route_summary_does_not_treat_melds_or_triplets_as_future_koutsu(self):
        recommend = recommend_card(
            cards=[3, 4, 5, 5, 5, 7, 7, 20, 21, 25, 50],
            suits=[[18, 19, 20]],
            discards=[[], [], [], []],
            discards_op=[[], [], [], []],
            remain_num=80,
            hun=22,
            king_card_second=23,
        )

        summary = runtime_game_config.commonInfo.hand_structure_summary + "\n" + runtime_game_config.commonInfo.ph_route_summary
        card_summary = runtime_game_config.cardInfo[recommend].after_recommended_card

        self.assertIn("再摸一张才能成刻", summary)
        self.assertIn("不应再解释成“再摸一张就能成刻”", summary)
        self.assertIn("已经成型的刻子", summary)
        self.assertIn("副露", card_summary)

    def test_ph_key_tile_notes_distinguish_bu_ke_and_bu_shun(self):
        recommend_card(
            cards=[3, 4, 5, 5, 5, 7, 7, 20, 21, 25, 50],
            suits=[[18, 19, 20]],
            discards=[[], [], [], []],
            discards_op=[[], [], [], []],
            remain_num=80,
            hun=22,
            king_card_second=23,
        )

        summary = runtime_game_config.commonInfo.ph_route_summary
        self.assertIn("【七万】当前手里已有两张，再来一张是把对子补成刻子", summary)
        self.assertIn("不宜写成补对", summary)
        self.assertIn("【三条】这张的作用主要是【四条、五条】这组搭子补成顺子", summary)
        self.assertIn("【五万】当前手里已经有三张，本身就是现成刻子", summary)

    def test_recommend_card_resets_singleton_runtime_state(self):
        request_a = {
            "cards": [3, 4, 5, 7, 9, 17, 20, 53, 54, 50, 51],
            "suits": [[50, 51, 52]],
            "discards": [[54, 41, 6, 40, 40, 7, 3, 53, 41, 38], [41, 55, 52, 33, 33, 25, 25, 52, 2, 18, 52], [50, 40, 1, 24, 7, 49, 18, 55, 54, 7, 9], [51, 55, 1, 5, 1, 6, 38, 33, 49, 18, 18]],
            "discards_op": [[[50, 51, 52]], [[23, 23, 23]], [], [[53, 53, 53], [8, 8, 8]]],
            "remain_num": 84,
            "round": 1,
            "seat_id": 0,
            "hun": 3,
            "king_card_second": 4,
        }
        request_b = {
            "cards": [3, 4, 5, 6, 6, 17, 17, 17, 53, 53, 54, 9, 51, 49],
            "suits": [],
            "discards": [[54, 41, 6, 40, 40, 7, 3, 53, 41, 38], [41, 55, 52, 33, 33, 25, 25, 52, 2, 18, 52], [50, 40, 1, 24, 7, 49, 18, 55, 54, 7, 9], [51, 55, 1, 5, 1, 6, 38, 33, 49, 18, 18]],
            "discards_op": [[[50, 51, 52]], [[23, 23, 23]], [], [[53, 53, 53], [8, 8, 8]]],
            "remain_num": 84,
            "round": 1,
            "seat_id": 0,
            "hun": 3,
            "king_card_second": 4,
        }

        recommend_card(**request_a)
        recommend_card(**request_b)

        self.assertEqual(len(runtime_game_config.recommended_hu_types_ting), 3)
        self.assertEqual(len(runtime_game_config.commonInfo.hand_cards), len(request_b["cards"]))

    def test_recommend_op_generates_reason_fields(self):
        result = recommend_op(
            op_card=49,
            cards=[3, 4, 5, 5, 7, 7, 9, 17, 18, 19, 53, 50, 51],
            suits=[],
            discards=[[54, 41, 6, 40, 40, 7, 3, 53, 41, 38], [41, 55, 52, 33, 33, 25, 25, 52, 2, 18, 52], [50, 40, 1, 24, 7, 49, 18, 55, 54, 7, 9], [51, 55, 1, 5, 1, 6, 38, 33, 49, 18, 18]],
            discards_op=[[[50, 51, 52]], [[23, 23, 23]], [], [[53, 53, 53], [8, 8, 8]]],
            remain_num=74,
            hun=3,
            king_card_second=4,
        )

        self.assertIsInstance(result, tuple)
        self.assertEqual(len(runtime_game_config.commonInfo.before_action_ting), 3)
        self.assertTrue(runtime_game_config.opInfo)
        first = next(iter(runtime_game_config.opInfo.values()))
        self.assertTrue(first.op_reason or first.unop_reason)


    def test_recommend_card_marks_card_only_analysis_scope(self):
        recommend_card(
            cards=[3, 4, 5, 5, 5, 20, 21, 41],
            suits=[[18, 19, 20], [7, 7, 7]],
            discards=[[], [], [], []],
            discards_op=[[], [], [], []],
            remain_num=80,
            hun=22,
            king_card_second=23,
        )

        self.assertIn("不包含吃、碰、杠的操作建议", runtime_game_config.commonInfo.analysis_scope_summary)

    def test_recommend_card_uses_exact_ting_tiles_after_recommended_discard(self):
        recommend_card(
            cards=[3, 4, 5, 5, 5, 20, 21, 41],
            suits=[[18, 19, 20], [7, 7, 7]],
            discards=[[], [], [], []],
            discards_op=[[], [], [], []],
            remain_num=80,
            hun=22,
            king_card_second=23,
        )

        self.assertEqual(runtime_game_config.commonInfo.recommended_card, "九筒")
        self.assertEqual(runtime_game_config.commonInfo.ph_exact_ting_tiles, ["三条", "六条", "七条"])
        self.assertIn("真实听口只有", runtime_game_config.commonInfo.ph_route_summary)
        self.assertNotIn("六万", runtime_game_config.commonInfo.ph_route_summary)
        self.assertNotIn("九万", runtime_game_config.commonInfo.ph_route_summary)

    def test_recommend_card_prefers_safer_discard_when_scores_are_tied(self):
        self.game_config.PH_xts = 2
        self.game_config.QD_xts = 14
        self.game_config.SSL_xts = 14
        self.game_config.cardInfo = {}
        self.game_config.LEFT_NUM = [4] * 34
        self.game_config.LEFT_NUM[MJ.convert_hex2index(41)] = 4
        self.game_config.LEFT_NUM[MJ.convert_hex2index(50)] = 1

        nine_dot = self._card(41, "九筒")
        south = self._card(50, "南风")
        for info in (nine_dot, south):
            info.ph_take_cards = {}
            info.ph_take_cards_comb = []
            info.ph_valid_cards_cnt = 0

        selected = _select_recommend_card({41: 1.0, 50: 1.0}, [41, 50])
        self.assertEqual(selected, 50)

    def test_recommended_ph_discard_description_uses_exact_ting_tiles_with_counts(self):
        recommend = recommend_card(
            cards=[3, 4, 5, 5, 5, 20, 21, 41],
            suits=[[18, 19, 20], [7, 7, 7]],
            discards=[[], [], [], []],
            discards_op=[[], [], [], []],
            remain_num=80,
            hun=22,
            king_card_second=23,
        )

        description = runtime_game_config.cardInfo[recommend].PH_discard_description
        self.assertIn("真实听口为", description)
        self.assertIn("【三条】", description)
        self.assertIn("【六条】", description)
        self.assertIn("【七条】", description)
        self.assertRegex(description, r"【三条】（剩余\d+张）")
        self.assertRegex(description, r"【六条】（剩余\d+张）")
        self.assertRegex(description, r"【七条】（剩余\d+张）")
        self.assertIn("对应听口及场外推测剩余张数为", description)

    def test_common_info_repr_prefers_safe_meld_and_ting_fields(self):
        recommend_card(
            cards=[3, 4, 5, 5, 5, 20, 21, 41],
            suits=[[18, 19, 20], [7, 7, 7]],
            discards=[[], [], [], []],
            discards_op=[[], [], [], []],
            remain_num=80,
            hun=22,
            king_card_second=23,
        )

        rendered = repr(runtime_game_config.commonInfo)
        self.assertIn("suits_detail=['\u3010\u4e8c\u6761\u3001\u4e09\u6761\u3001\u56db\u6761\u3011（\u987a\u5b50\uff09', '\u3010\u4e03\u4e07\u3001\u4e03\u4e07\u3001\u4e03\u4e07\u3011（\u523b\u5b50\uff09']", rendered)
        self.assertIn("analysis_scope_summary='\u672c\u6b21\u4ec5\u4e3a\u5f53\u524d\u8f6e\u7684\u51fa\u724c\u5206\u6790\uff0c\u4e0d\u5305\u542b\u5403\u3001\u78b0\u3001\u6760\u7684\u64cd\u4f5c\u5efa\u8bae\u3002'", rendered)
        self.assertIn("ph_exact_ting_tiles=['\u4e09\u6761', '\u516d\u6761', '\u4e03\u6761']", rendered)
        self.assertNotIn("suits=[[", rendered)

    def test_recommend_op_skips_same_tile_when_open_triplet_already_exists(self):
        result = recommend_op(
            op_card=7,
            cards=[3, 4, 5, 7, 7, 20, 21, 41],
            suits=[[18, 19, 20], [7, 7, 7]],
            discards=[[], [], [], []],
            discards_op=[[], [], [], []],
            remain_num=80,
            hun=22,
            king_card_second=23,
        )

        self.assertEqual(result[0], [])
        for info in runtime_game_config.opInfo.values():
            self.assertNotEqual(info.op_name, "碰")
            self.assertNotEqual(info.op_name, "明杠")


if __name__ == "__main__":
    unittest.main()




















