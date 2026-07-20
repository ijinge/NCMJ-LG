import json
from dataclasses import asdict

from rule_recommendation import recommend_card,recommend_op
from utils import CommonInfo, CardInfo, OpInfo
from GameConfig import GameConfig
game_config = GameConfig()
from utils.RedisUtils import RedisClient


room_id = 252822
redisClient = RedisClient(host="192.168.52.128")
name = {1: '一万', 2: '二万', 3: '三万', 4: '四万', 5: '五万', 6: '六万', 7: '七万', 8: '八万', 9: '九万',
            17: '一条', 18: '二条', 19: '三条', 20: '四条', 21: '五条', 22: '六条', 23: '七条', 24: '八条', 25: '九条',
            33: '一筒', 34: '二筒', 35: '三筒', 36: '四筒', 37: '五筒', 38: '六筒', 39: '七筒', 40: '八筒', 41: '九筒',
            49: '东风', 50: '南风', 51: '西风', 52: '北风', 53: '红中', 54: '发财', 55: '白板'}

def initInfo(input):
    cards = request['cards']
    suits = request["suits"]
    discards = request["discards"]
    discards_op = request["discards_op"]
    king_card_first = request["king_card_first"]
    king_card_second = request["king_card_second"]
    cards.sort()
    [e.sort() for e in suits]

    out_card =  recommend_card(cards=cards,suits=suits,discards=discards,discards_op=discards_op,hun=king_card_first,king_card_second=king_card_second)
    game_config.commonInfo.recommended_card = name[out_card]
    print('推荐出牌：', name[out_card])
    print("场面信息：",game_config.commonInfo)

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

    # 3. 写入 Redis
    redisClient.set(
        f"{redisClient.CARD_PREFIX}{room_id}",
        json.dumps(payload, ensure_ascii=False),
    )
    

def initOpInfo(request_op):
    opcard = request_op['opcard']
    cards = request_op['cards']
    suits = request_op["suits"]
    discards = request_op["discards"]
    discards_op = request_op["discards_op"]
    king_card_first = request_op["king_card_first"]
    king_card_second = request_op["king_card_second"]
    print(recommend_op(op_card=opcard, cards=cards, suits=suits, discards=discards, discards_op=discards_op, remain_num=74, hun=king_card_first,king_card_second=king_card_second))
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


if __name__ == '__main__':

    #===========================推荐出牌===================================
    # request = {"discards": [[0x37, 0x33], [0x29, 0x34], [0x37], [0x35, 5]],
    #            "discards_op": [[], [], [], [[7, 8, 9]]],
    #            "fei_king": 0,
    #            "hands": [[0x36, 3, 6, 0x11, 0x12, 0x13, 0x21, 0x21, 0x22, 0x25, 0x27, 0x28, 0x29, 0x25],
    #                      [0],
    #                      [0],
    #                      [0]],
    #            "king_card": 0x36,  # 宝牌
    #            "round": 2,  # 进行轮数
    #            "seat_id": 0,  # 自己的座位ID
    #            "user_cards": {
    #                "hand_cards": [0x36, 3, 6, 0x11, 0x12, 0x13, 0x21, 0x21, 0x22, 0x25, 0x27, 0x28, 0x29, 0x25],
    #                "operate_cards": []
    #                },
    #            }
    id = 16
    room_id = 10
    request = {
        "cards": [3,4,5,7,9,17,20,53,54,50,51],
        "suits": [[50,51,52]],
        "discards": [[54,41,6,40,40,7,3,53,41,38],[41,55,52,33,33,25,25,52,2,18,52],[50,40,1,24,7,49,18,55,54,7,9],[51,55,1,5,1,6,38,33,49,18,18]],
        "discards_op": [[[50,51,52]],[[23,23,23]],[],[[53,53,53],[8,8,8]]],
        "remain_num": 84,
        "round": 1,
        "seat_id": 0,
        "king_card_first": 3,
        "king_card_second":4
    }
    # 当前场面信息
    initInfo(request)
    
    # request_op = {
    #     "cards": [3,4, 5,5, 7,7, 9,17,18,19, 53, 50, 51],
    #     "suits": [],
    #     "discards": [[54, 41, 6, 40, 40, 7, 3, 53, 41, 38], [41, 55, 52, 33, 33, 25, 25, 52, 2, 18, 52],
    #                  [50, 40, 1, 24, 7, 49, 18, 55, 54, 7, 9], [51, 55, 1, 5, 1, 6, 38, 33, 49, 18, 18]],
    #     "discards_op": [[[50, 51, 52]], [[23, 23, 23]], [], [[53, 53, 53], [8, 8, 8]]],
    #     "opcard" : 49,
    #     "remain_num": 84,
    #     "round": 1,
    #     "seat_id": 0,
    #     "king_card_first": 3,
    #     "king_card_second": 4
    # }
    # initOpInfo(request_op)



