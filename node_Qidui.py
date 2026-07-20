import copy
import lib_MJ as MJ  # 使用的一些库函数
from GameConfig import GameConfig
import itertools
from collections import Counter
game_config = GameConfig()


class Node_Qidui:
    def __init__(self,take=None, AA=[], T1=[], raw=[],taking_set=[], king_num=0):
        """
        七对节点变量初始化
        :param take: 摸牌
        :param AA: 对子集合
        :param T1: 单张牌集合
        :param raw: 待扩展集合
        :param taking_set: 已摸牌集合
        :param king_num: 未使用的宝数量
        """
        self.take = take
        self.AA=AA
        self.T1 = T1
        self.raw = raw
        self.taking_set = taking_set
        self.king_num = king_num
        self.children = []

    def add_child(self,child):
        self.children.append(child)

    def node_info(self):
        print ('AA:',self.AA,'T1:',self.T1,'raw:',self.raw,'taking_set:',self.taking_set,'king_num',self.king_num)


class Qidui:
    def __init__(self,cards,suits,king_card,king_card_second,fei_king = 0,padding=[]):
        """
        七对类变量初始化
        :param cards: 手牌
        :param suits: 副露
        :param king_card: 正精
        :param king_card_second: 副精
        :param fei_king: 飞宝数量
        :param padding: 填充牌，op操作时填充-1 ，一般来说，七对不会有这种操作
        """
        self.cards = cards
        self.suits = suits
        self.king_card = king_card
        self.king_card_second = king_card_second
        self.fei_king = fei_king
        self.discard_score = {}
        self.king_num = cards.count(king_card) + cards.count(king_card_second)
        self.padding=padding
        self.tree_list = []
        self.discard_state = {}

    def qidui_CS(self):
        """
        计算七对组合的生成
        :return:
        """
        CS = [[],[],14]
        if self.suits:
            return CS
        cards_rm_king = copy.copy(self.cards)
        for i in range(self.cards.count(self.king_card)):
            cards_rm_king.remove(self.king_card)  #去除King的手牌

        for i in range(self.cards.count(self.king_card_second)):
            cards_rm_king.remove(self.king_card_second)

        for card in list(set(cards_rm_king)):
            n = cards_rm_king.count(card)
            if n==1:
                CS[1].append(card)
            elif n==2:
                CS[0].append([card,card])
            elif n==3:
                CS[0].append([card,card])
                CS[1].append(card)
            elif n==4:
                CS[0].append([card,card])
                CS[0].append([card,card])
        king_num = self.king_num
        # 这里把宝用掉
        while king_num>0:
            if len(CS[0]) + king_num > 7:
                CS[0].append([self.king_card,self.king_card])
                king_num-=2
            else:
                CS[0].append([0, 0])
                king_num-=1
        CS[-1]-=len(CS[0])*2+(7-len(CS[0]))
        # CS[-1]+=2  # todo 这里给七对的xt+2，减少后面选择打七对的概率
        # if CS[-1]>=4:  # todo  如果对子的数量过少，不建议打七对
        #     CS[-1] = 14
        if CS[-1]<0:
            CS[-1]=0
        return CS

    def expand_node(self,node):
        """
        节点扩展
        :param node:
        :return:
        """
        # 与平胡类似，先生成待扩展集合，再进行节点扩展
        if len(node.AA)==7:  #胡牌判断
            return
        else:
            if node.raw !=[]:
                # for card in node.raw:
                card = node.raw[-1]
                node.raw.pop()
                AA = copy.copy(node.AA)
                AA.append([card, card])
                taking_set = copy.copy(node.taking_set)
                taking_set.append(card)
                child = Node_Qidui(take=card, AA=AA, T1=node.T1, raw=node.raw,taking_set=taking_set, king_num=node.king_num)
                node.add_child(child=child)
                self.expand_node(node=child)
            else:
                if node.T1 != []:
                    t1_sets = copy.copy(node.T1)
                    # if -1 in t1_sets:
                    #     t1_sets.remove(-1)
                    T1 = copy.copy(node.T1)
                    for t1_set in itertools.combinations(t1_sets, min(7 - len(node.AA),len(t1_sets))):
                        node.T1 = copy.copy(T1)
                        node.raw = list(t1_set)
                        for t1 in node.raw:
                            node.T1.remove(t1)
                        self.expand_node(node=node)

    def generate_tree(self):
        """
        生成树
        :return:
        """
        CS = self.qidui_CS()
        # print "qidui CS",CS
        node = Node_Qidui(take=None, AA=CS[0], T1=CS[1], taking_set=[], king_num=self.king_num)
        self.tree_list.append(node)
        self.expand_node(node=node)

    def fan(self,node):
        """
        七对番型
        :param node:
        """
        fan = 4  # 七对本身算一番、自摸又算一番
        return 4

    def evaluate(self,node):
        """
        节点评估值计算
        :param node:
        :return:
        """
        if node.children==[]:
            if len(node.AA)==7:
                #node.node_info()
                hu_qd_taking_cards = []
                taking_set_sorted = sorted(node.taking_set)
                value = 1
                for card in taking_set_sorted:
                    # print "card",card
                    if card == -1:
                        value = 1.0/34
                    else:
                        hu_qd_taking_cards.append({MJ.mapToName(card): game_config.LEFT_NUM[MJ.convert_hex2index(card)]})
                        if not any(MJ.mapToName(card) in map for map in game_config.commonInfo.hu_QD_taking_cards):
                            game_config.commonInfo.hu_QD_taking_cards.update(
                                {MJ.mapToName(card): game_config.LEFT_NUM[MJ.convert_hex2index(card)]})
                        value *=game_config.T_SELFMO[MJ.convert_hex2index(card)]
                fan = self.fan(node=node)
                #print('QD',fan,value)
                score = value * fan
                discards=node.T1+self.padding

                for discard in discards:
                    if discard not in self.discard_state.keys():
                        self.discard_state[discard]=[[],[]]
                        self.discard_state[discard][0].append(taking_set_sorted)
                        self.discard_state[discard][-1].append(score)
                    elif taking_set_sorted not in self.discard_state[discard][0]:
                        self.discard_state[discard][0].append(taking_set_sorted)
                        self.discard_state[discard][-1].append(score)
        else:
            for child in node.children:
                self.evaluate(child)

    def get_discard_score(self):
        """
        生成所有合理出牌的评估值
        :return: {card:score}
        """
        # t1 = time.time()
        self.generate_tree()
        # t2 = time.time()
        for tree in self.tree_list:
            self.evaluate(tree)
        # t3=time.time()
        # print ("qidui time",t2-t1,t3-t2)
        # for discard in self.discard_state.keys():
        #     if discard not in self.discard_score:
        #         self.discard_score[discard] = 0
        #     self.discard_score[discard] = sum(self.discard_state[discard][-1])

        # print(self.discard_state.keys())
        for discard in self.discard_state.keys():
            if discard == -1:
                continue
            qd_take_cards_comb = [
                [MJ.mapToName(c) for c in group]
                for group in self.discard_state[discard][0]  # 这里 group 已经是 list[int]
            ]
            game_config.cardInfo[discard].qd_take_cards_comb = qd_take_cards_comb

            name_counter = Counter(
                name for group in qd_take_cards_comb
                for name in group
            )
            total_comb = len(qd_take_cards_comb)
            threshold = max(1, int(total_comb * 0.30))

            key_cards = {
                name: game_config.LEFT_NUM[MJ.convert_hex2index(MJ.nameToMap(name))]
                for name, cnt in name_counter.items()
                if cnt >= threshold
            }
            game_config.cardInfo[discard].qd_take_cards = key_cards
            game_config.cardInfo[discard].qd_valid_cards_cnt = sum(key_cards.values())
            if discard not in self.discard_score:
                self.discard_score[discard] = 0
            self.discard_score[discard] = sum(self.discard_state[discard][-1])
        return self.discard_score