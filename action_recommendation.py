import copy
import time
from evaluate import get_score_dict
import lib_MJ as MJ  # 使用的一些库函数
from GameConfig import GameConfig
import Utils2


game_config = GameConfig()

def recommend_card(cards=[], suits=[], discards=[], discards_op=[], remain_num=136, hun = None,king_card_second=None,
                   round=0, seat_id=0) -> int:
    """
    功能：推荐出牌接口
    思路：使用向胡数作为牌型选择依据，对最小 xts 的牌型，再调用相应的牌型类出牌决策
    :param cards: 手牌
    :param suits: 副露
    :param discards: 弃牌
    :param discards_op: 场面副露
    :param remain_num: 剩余牌
    :param hun: 混牌，赖子牌
    :param king_card_second: 副精,赖子牌
    :return: outCard 推荐出牌
    """
    game_config.KING_CARD = hun
    game_config.KING_CARD_SECOND = king_card_second
    game_config.ROUND = round
    game_config.TIME_START = time.time()
    # 计算获取概率
    game_config.LEFT_NUM, _ = Utils2.trandfer_discards(discards=discards, discards_op=discards_op, handcards=cards)
    REMAIN_NUM = max(1,min(sum(game_config.LEFT_NUM), remain_num))  #剩余牌的总数


    # if round <8:
    game_config.T_SELFMO = [float(i) / REMAIN_NUM for i in game_config.LEFT_NUM]
        # print(T_SELFMO)
    # game_config.T_SELFMO = Utils2.calc_all_draw_probs(discards=discards, discards_op=discards_op, handcards=cards, remain_num=REMAIN_NUM)
    # print(game_config.T_SELFMO)
    #print([float(i) / REMAIN_NUM for i in game_config.LEFT_NUM])
    # 计算所有可能出牌的评估值
    score_dict, _, _ = get_score_dict(cards=cards, suits=suits, king_card=hun,king_card_second=king_card_second,fei_king=0, padding=[], max_xts=14)
    # print("score_dict", score_dict)
    if score_dict != {}:
        # score_dict_max = score_dict[max(score_dict, key=lambda x: score_dict[x])]
        recommend_card = max(score_dict, key=lambda x: score_dict[x])
    else: # 手牌可能已经胡了，这里出一张牌，一般不可能发生
        recommend_card = cards[-1]
        # logger.error("no card be recommonded,cards=%s,suits=%s,king_card=%s",cards, suits, king_card)
    end = time.time()
    if end - game_config.TIME_START > 3:  # 超时输出
        pass
    #     logger.error("overtime %s,%s,%s,%s", end - TIME_START, cards, suits, king_card)
    # logger.info("recommend_card %s",recommend_card)
    return recommend_card


# 这里吃碰有限制，主要是下次轮一手时，不能打出置灰牌！
def recommend_op(op_card, cards=[], suits=[], discards=[], discards_op=[], remain_num=136, hun=0,king_card_second=0, canLiang=False,
                 self_turn=False, isHu=False, round=0):

    """
    功能：动作决策接口
    思路：使用向胡数作为牌型选择依据，对最小 xts 的牌型，再调用相应的牌型类动作决策
    :param op_card: 操作牌
    :param cards: 手牌
    :param suits: 副露
    :param discards: 弃牌
    :param discards_op: 场面副露
    :param hun: 主精
    :param king_card_second : 副精
    :param self_turn: 是否是自己回合
    :param canLiang: 亮风权限
    :param isHu: 是否胡牌
    :return: [],isHu 动作组合牌，是否胡牌    [东南西]则表示亮风，[a]则表示潇洒/可胡
    """
    if isHu:      # 有胡必胡，无需考虑
        return [], True

    #print('op_card:',op_card)
    # 更新全局变量
    game_config.TIME_START = time.time()
    game_config.LEFT_NUM, discards_list = Utils2.trandfer_discards(discards=discards, discards_op=discards_op, handcards=cards)
    # if game_config.remain_num == 0:
    #     game_config.remain_num = 1
    game_config.REMAIN_NUM = sum(game_config.LEFT_NUM)
    if round > 100:
        game_config.T_SELFMO = []
    else:
        game_config.T_SELFMO = [float(i) / game_config.REMAIN_NUM for i in game_config.LEFT_NUM]

    # t1tot3_dict = MJ.t1tot3_info(T_selfmo=T_SELFMO, RT1=[], RT2=[], RT3=[])
    # t2tot3_dict = MJ.t2tot3_info(T_selfmo=T_SELFMO, RT1=[], RT2=[], RT3=[])
    #计算操作前评估值
    cards_pre = copy.copy(cards)
    # cards_pre.append(-1) #加入一张0作为下次摸到的牌，并提升一定的概率a
    score_dict_pre, min_xts_pre, _ = get_score_dict(cards=cards_pre,suits=suits,king_card=hun,king_card_second=king_card_second,fei_king=0,padding=[-1])
    # xts_pre = min
    if score_dict_pre!={}:
        score_pre = max(score_dict_pre.values())   #选一个最大的score值作为操作前
    else:
        score_pre = 0
    #计算操作后的评估值
    #确定可选动作
    set_cards = list(set(cards))
    if self_turn: #自己回合，暗杠或补杠，有杠必杠
        for card in set_cards:
            if cards.count(card)==4:
                return [card,card,card,card],False
        for suit in suits:
            if suit.count(suit[0])==3 and suit[0] in cards:
                return suit+[suit[0]],False
    else: #其他玩家回合 #明杠，吃碰
        if cards.count(op_card)==3:  #杠
            return [op_card,op_card,op_card,op_card],False

        op_sets = []#可操作的集合
        #print(canchi)

        if cards.count(op_card) >= 2:
            op_sets.append([op_card,op_card])
        # 吃
        else :
            # 计算可吃组合
            if op_card<0x30: #字牌不能吃
                rm_sets = [[op_card-2,op_card-1],[op_card-1,op_card+1],[op_card+1,op_card+2]]#所有可能操作的集合
            elif op_card > 48:
                if op_card == 49:
                    rm_sets = [[50, 51], [50, 52], [51, 52]]
                if op_card == 50:
                    rm_sets = [[49, 51], [49, 52], [51, 52]]
                if op_card == 51:
                    rm_sets = [[49, 50], [49, 52], [50, 52]]
                if op_card == 52:
                    rm_sets = [[49, 50], [49, 51], [50, 51]]
                if op_card == 53:
                    rm_sets = [[54, 55]]
                if op_card == 54:
                    rm_sets = [[53, 55]]
                if op_card == 55:
                    rm_sets = [[53, 54]]
            else:
                rm_sets = []
            for op_set in rm_sets:
                if op_set[0] in cards and op_set[1] in cards:
                    op_sets.append(op_set)

        #print(op_sets)
        score_set = []
        for op_set in op_sets:
            cards_ = copy.copy(cards)
            cards_.remove(op_set[0])
            cards_.remove(op_set[1])
            suits_ = MJ.deepcopy(suits)
            suits_.append(sorted(op_set+[op_card]))
            score_dict, _, _ = get_score_dict(cards=cards_, suits=suits_,king_card=hun,king_card_second=king_card_second, fei_king=0, padding=[], max_xts=min_xts_pre)
            # max_discard = max(score_dict, key=lambda x: score_dict[x])
            # print ("score_dict",score_dict)
            if score_dict!={}:
                score = max(score_dict.values())
                score_set.append(score)
        if time.time() - game_config.TIME_START > 3:
            pass
            # logger.warning("op time out %s", time.time() - TIME_START)
        # print('op_set:',op_sets)
        # print('score_set:',score_set)
        #print(score_pre)
        if score_set==[]:
            return [], False
        else:
            max_score = max(score_set)
            # print max_score, score_pre
            # print('max_score:', max_score, 'score_pre', score_pre)
            if max_score > score_pre*1.05:
                return [op_card] + sorted(op_sets[score_set.index(max_score)]), False
    return [],False


if __name__ == '__main__':
    name = {1: '一万', 2: '二万', 3: '三万', 4: '四万', 5: '五万', 6: '六万', 7: '七万', 8: '八万', 9: '九万',
            17: '一条', 18: '二条', 19: '三条', 20: '四条', 21: '五条', 22: '六条', 23: '七条', 24: '八条', 25: '九条',
            33: '一筒', 34: '二筒', 35: '三筒', 36: '四筒', 37: '五筒', 38: '六筒', 39: '七筒', 40: '八筒', 41: '九筒',
            49: '东风', 50: '西风', 51: '南风', 52: '北风', 53: '红中', 54: '白板', 55: '发财'}
    # request = {
    #     "cards": [3,4,5,7,9,17,20,53,54,50,51],
    #     "suits": [[50,51,52]],
    #     "discards": [[54,41,6,40,40,7,3,53,41,38],[41,55,52,33,33,25,25,52,2,18,52],[50,40,1,24,7,49,18,55,54,7,9],[51,55,1,5,1,6,38,33,49,18,18]],
    #     "discards_op": [[[50,51,52]],[[23,23,23]],[],[[53,53,53],[8,8,8]]],
    #     "remain_num": 84,
    #     "round": 1,
    #     "seat_id": 0,
    #     "king_card_first": 3,
    #     "king_card_second":4
    # }
    # 七对
    # request = {
    #     "cards": [3, 4, 5, 6, 6, 17, 17,17,53, 53, 54, 9, 51,49],
    #     "suits": [],
    #     "discards": [[54, 41, 6, 40, 40, 7, 3, 53, 41, 38], [41, 55, 52, 33, 33, 25, 25, 52, 2, 18, 52],
    #                  [50, 40, 1, 24, 7, 49, 18, 55, 54, 7, 9], [51, 55, 1, 5, 1, 6, 38, 33, 49, 18, 18]],
    #     "discards_op": [[[50, 51, 52]], [[23, 23, 23]], [], [[53, 53, 53], [8, 8, 8]]],
    #     "remain_num": 84,
    #     "round": 1,
    #     "seat_id": 0,
    #     "king_card_first": 3,
    #     "king_card_second": 4
    # }
    c = [3, 4, 4, 8, 8, 9, 17, 22, 35, 37, 37, 38, 36, 20]
    request = {
        "cards": [2, 2, 4, 5, 6, 18, 19, 39, 40, 40, 50, 1, 55],
        "suits": [],
        "discards": [[33], [49, 55, 24], [22, 9, 35], [52]],
        "discards_op": [[], [[9, 9, 9]], [], []],
        "remain_num": len([33, 41, 34, 49, 5, 18, 25, 18, 55, 21, 8, 25, 19, 17, 36, 1, 5, 51, 34, 24, 50, 51, 8, 7, 35,
                           37, 54, 54, 51, 17, 41, 6, 39, 36, 24, 3, 41, 19, 23, 21, 39, 7, 21, 17, 41, 24, 33, 55, 38,
                           5, 49, 2, 52, 39, 23, 7, 20, 2, 53, 22, 54, 4, 52, 34, 54, 22, 50, 53, 37, 49, 6, 40, 53, 52,
                           23, 35, 18]),
        "round": 1,
        "seat_id": 3,
        "king_card_first": 18,
        "king_card_second": 19
    }

    cards = request['cards']
    suits = request["suits"]
    discards = request["discards"]
    discards_op = request["discards_op"]
    king_card_first = request["king_card_first"]
    king_card_second = request["king_card_second"]



    for key in request['cards']:
        print(name[key], end=' ')
    print()
    rec = recommend_card(cards=cards,suits=suits,discards=discards,discards_op=discards_op,hun=king_card_first,king_card_second=king_card_second)
    print(f"推荐出牌:   {name[rec]}")

    request_op = {
        "cards": [3,4, 5,5, 7,7, 9,17,18,19, 53, 50, 52],
        "suits": [],
        "discards": [[54, 41, 6, 40, 40, 7, 3, 53, 41, 38], [41, 55, 52, 33, 33, 25, 25, 52, 2, 18, 52],
                     [50, 40, 1, 24, 7, 49, 18, 55, 54, 7, 9], [51, 55, 1, 5, 1, 6, 38, 33, 49, 18, 18]],
        "discards_op": [[[50, 51, 52]], [[23, 23, 23]], [], [[53, 53, 53], [8, 8, 8]]],
        "opcard" : 49,
        "remain_num": 84,
        "round": 1,
        "seat_id": 0,
        "king_card_first": 3,
        "king_card_second": 4
    }

    opcard = request_op['opcard']
    cards = request_op['cards']
    suits = request_op["suits"]
    discards = request_op["discards"]
    discards_op = request_op["discards_op"]
    king_card_first = request_op["king_card_first"]
    king_card_second = request_op["king_card_second"]

    print(recommend_op(op_card=opcard, cards=cards, suits=suits, discards=discards, discards_op=discards_op, remain_num=74, hun=king_card_first,king_card_second=king_card_second))

