import json
from dataclasses import asdict
from flask import Flask, request, jsonify
from sympy import false
from rule_recommendation import recommend_card,recommend_op
from NCMJQA import initInfo, initOpInfo
from GameConfig import GameConfig
from utils.RedisUtils import RedisClient

app = Flask(__name__)

# ---------- 全局单例 ----------
game_config = GameConfig()

room_id = 1
redisClient = RedisClient(host="192.168.52.128")
# ---------- 常量 ----------
name = {1: '一万', 2: '二万', 3: '三万', 4: '四万', 5: '五万', 6: '六万', 7: '七万', 8: '八万', 9: '九万',
            17: '一条', 18: '二条', 19: '三条', 20: '四条', 21: '五条', 22: '六条', 23: '七条', 24: '八条', 25: '九条',
            33: '一筒', 34: '二筒', 35: '三筒', 36: '四筒', 37: '五筒', 38: '六筒', 39: '七筒', 40: '八筒', 41: '九筒',
            49: '东风', 50: '南风', 51: '西风', 52: '北风', 53: '红中', 54: '发财', 55: '白板'}

def initInfo(request,room_id):
    user_cards = request.get('user_cards', {})
    king_cards = request.get('king_cards', [])
    king_card_first = king_cards[0]
    king_card_second = king_cards[1]
    discards = request.get('discards', [])
    discards_op = request.get('discards_op', [])
    hand_cards = user_cards.get('hand_cards', [])
    operate_cards = discards_op[0]
    hand_cards.sort()
    [e.sort() for e in operate_cards]

    out_card = recommend_card(cards=hand_cards, suits=operate_cards, discards=discards, discards_op=discards_op, hun=king_card_first,
                              king_card_second=king_card_second)
    game_config.commonInfo.recommended_card = name[out_card]

    print('推荐出牌：', name[out_card])
    print("场面信息：", game_config.commonInfo)
    redisClient.set_object(redisClient.COMMON_PREFIX + f"{room_id}", game_config.commonInfo)

    # 1. 需要落盘的字段清单（精确到 28 个）
    SAVE_FIELDS = {
        # 手牌相关信息
        "name",
        "is_first_king_card",
        "is_second_king_card",
        "is_jiang",
        "is_kezi",
        "is_shunzi",
        "is_recommended",
        "jiangs",
        "sz",
        "kz",
        "ab",
        "ssl_cmb",
        # 操作相关信息
        "penged_probability",
        "penged_description",
        "dianhu_description",
        "after_recommended_card",
        "experience_message",
        # 各玩法弃/不弃原因
        "PH_discard_description",
        "PH_undiscard_description",
        "QD_discard_description",
        "QD_undiscard_description",
        "SSL_discard_description",
        "SSL_undiscard_description",
    }

    payload = [
        {k: v for k, v in asdict(c).items() if k in SAVE_FIELDS}
        for c in game_config.cardInfo.values()
    ]

    # for c in game_config.cardInfo.values():
    #     print(c)

    # 3. 写入 Redis
    redisClient.set(
        f"{redisClient.CARD_PREFIX}{room_id}",
        json.dumps(payload, ensure_ascii=False),
    )

    return {"recommended_card": name[out_card]}

def initOpInfo(input,room_id):
    user_cards = input.get('user_cards', {})
    out_card = input.get('out_card', 0)
    king_cards = input.get('king_cards', [])
    king_card_first = king_cards[0]
    king_card_second = king_cards[1]
    discards_op = input.get('discards_op', [])
    discards = input.get('discards', [])
    hand_cards = user_cards.get('hand_cards', [])
    # todo bug
    #operate_cards = user_cards.get('operate_cards', [])
    operate_cards = discards_op[0]
    hand_cards.sort()
    [e.sort() for e in operate_cards]

    op_result = recommend_op(op_card=out_card, cards=hand_cards, suits=operate_cards, discards=discards, discards_op=discards_op,
                       remain_num=136, hun=king_card_first, king_card_second=king_card_second)
    print(op_result)
    redisClient.set_object(redisClient.COMMON_PREFIX + f"{room_id}", game_config.commonInfo)

    OP_SAVE_FIELDS = {
        "recommended_op",
        "op_name",
        "op_card",
        "action_cards",
        "after_action_ting",
        "ph_after_action_take_cards_comb",
        "ph_after_action_ting_cards",
        "is_add_fan",
        "op_reason",
        "unop_reason",
        "after_recommended_op",
    }

    payload = {
        action_key: {
            k: v for k, v in asdict(op_info).items()
            if k in OP_SAVE_FIELDS
        }
        for action_key, op_info in game_config.opInfo.items()
    }

    redisClient.set(
        f"{redisClient.OP_PREFIX}{room_id}",
        json.dumps(payload, ensure_ascii=False),
    )

    return {"recommended_op": op_result}

# --------------------------------------------------
@app.route("/api/card/<int:roomId>", methods=["POST"])
def api_init_info(roomId: int):
    try:
        print(roomId)
        req_json = request.get_json(force=True)
        print(req_json)
        resp = initInfo(req_json, roomId)
        return jsonify(errno=0, data=resp)
    except Exception as e:
        return jsonify(errno=1, msg=str(e)), 500


@app.route("/api/op/<int:roomId>", methods=["POST"])
def api_init_op_info(roomId: int):
    try:
        req_json = request.get_json(force=True)
        print(req_json)
        resp = initOpInfo(req_json, roomId)
        return jsonify(errno=0, data=resp)
    except Exception as e:
        print(e)
        return jsonify(errno=1, msg=str(e)), 500


# --------------------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=false)