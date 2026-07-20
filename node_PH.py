import copy
import lib_MJ as MJ  # 使用的一些库函数
from utils import CardInfo
from GameConfig import GameConfig
import itertools
from collections import Counter
game_config = GameConfig()
class Node_PH:
    def __init__(self, take, AAA, ABC, jiang, T2, T1, raw,taking_set, taking_set_w, king_num=0,
                 fei_king=0, baohuanyuan=False):
        self.take = take
        self.AAA = AAA
        self.ABC = ABC
        self.jiang = jiang
        self.T2 = T2
        self.T1 = T1
        self.raw = raw
        self.king_num = king_num
        self.fei_king = fei_king
        self.children = []
        self.taking_set = taking_set
        self.baohuanyuan = baohuanyuan
        self.taking_set_w = taking_set_w

    def add_child(self, child):
        self.children.append(child)

    def node_info(self):
        print ('AAA=',self.AAA, 'ABC=',self.ABC, 'jiang=',self.jiang, "T1=", self.T1, "T2=", self.T2, 'raw=',self.raw,
               'taking_set=',self.taking_set, 'king_num=',self.king_num, 'fei_king=',self.fei_king,'bsohuanyuan=', self.baohuanyuan)


class SearchTree_PH:
    """
    平胡搜索模块
    """
    def __init__(self, hand, suits,combination_sets, king_card,king_card_second,fei_king=0):
        """
        类变量初始化
        :param hand: 手牌
        :param suits: 副露
        :param combination_sets: 拆分组合集合
        :param king_card: 主精
        :param king_card_second: 副精
        :param fei_king: 飞宝数
        """
        self.hand = hand
        self.suits = suits
        self.combination_sets = combination_sets
        self.xts = combination_sets[0][-2]
        self.tree_dict = []
        self.king_card = king_card
        self.king_card_second = king_card_second
        self.fei_king = fei_king
        if king_card is not None:
            self.king_num = hand.count(king_card) + hand.count(king_card_second)
        else:
            self.king_num = 0
        self.discard_score = {}  # 出牌集合的评估值集合
        self.discard_state = {}  # 出牌集合的状态集合  {card：[[出card后希望获取的组合],[获取每个组合的评估值]]}
        self.node_num = 0  # 统计节点数目（观测值）
        self.chang_num = 0  # 统计状态不同但分数相同的节点 （观测值）

    def expand_node(self, node) -> None:
        """
        节点扩展.首先扩展将牌，再扩展t3:先扩展t2->t3,再t1->t3,使用itertools.combinations生成待扩展集合可以有效减少重复计算量
        :param node:
        :return: None
        """
        # node.node_info()
        #先定将
        if node.jiang==[]:
            has_jiang = False
            if node.king_num >= 2:  # 宝还原
                has_jiang = True  # 有宝还原时不再搜索无将情况
                child = Node_PH(take=-1, AAA=node.AAA, ABC=node.ABC, jiang=[self.king_card, self.king_card],
                                T2=node.T2,
                                T1=node.T1,
                                raw=node.raw,
                                taking_set=node.taking_set, taking_set_w=node.taking_set_w,
                                king_num=node.king_num - 2,
                                fei_king=node.fei_king, baohuanyuan=node.baohuanyuan)
                node.add_child(child=child)
                self.expand_node(child)

            if node.king_num > 0:  # 宝吊
                has_jiang = True  # 宝吊不再搜索无将
                taking_set = copy.copy(node.taking_set)
                taking_set.append(0)  # 填充0
                taking_set_w = copy.copy(node.taking_set_w)
                taking_set_w.append(1)
                child = Node_PH(take=0, AAA=node.AAA, ABC=node.ABC, jiang=[0, 0], T2=node.T2,
                                T1=node.T1, raw=node.raw,
                                taking_set=taking_set, taking_set_w=taking_set_w, king_num=node.king_num - 1,
                                fei_king=node.fei_king, baohuanyuan=False)
                node.add_child(child=child)
                self.expand_node(child)

            if node.king_num <= 1:
                for t2 in node.T2:  # 有将
                    T2 = MJ.deepcopy(node.T2)
                    # 从t2中找到对子作为将牌
                    if t2[0] == t2[1]:
                        has_jiang = True  # 有将不再搜索无将
                        T2.remove(t2)
                        child = Node_PH(take=-1, AAA=node.AAA, ABC=node.ABC, jiang=t2, T2=T2,
                                        T1=node.T1, raw=node.raw,
                                        taking_set=node.taking_set, taking_set_w=node.taking_set_w,
                                        king_num=node.king_num,
                                        fei_king=node.fei_king, baohuanyuan=False)  # 非宝吊宝还原
                        node.add_child(child=child)
                        self.expand_node(node=child)

            # 无将的情况
            if not has_jiang:  # todo 这里可以考虑有将时也扩展
                jiangs = copy.copy(node.T1)
                # 没有T1,则选择一个t2来扩展
                # todo 可以在有T1时也扩展该部分
                if jiangs == []:
                    for t2 in node.T2:
                        jiangs = t2
                        T2 = MJ.deepcopy(node.T2)
                        T2.remove(t2)
                        for t1 in jiangs:
                            taking_set = copy.copy(node.taking_set)
                            taking_set.append(t1)
                            taking_set_w = copy.copy(node.taking_set_w)
                            if len(node.AAA) + len(node.ABC)  == 4:
                                taking_set_w.append(6)
                            else:
                                taking_set_w.append(1)
                            T1 = copy.copy(jiangs)
                            T1.remove(t1)
                            child = Node_PH(take=t1, AAA=node.AAA, ABC=node.ABC, jiang=[t1, t1], T2=T2,
                                            T1=T1, raw=node.raw,
                                            taking_set=taking_set, taking_set_w=taking_set_w, king_num=node.king_num,
                                            fei_king=node.fei_king, baohuanyuan=False)
                            node.add_child(child=child)
                            self.expand_node(node=child)
                # 从T1中选择一张作为将
                else:
                    for t1 in jiangs:
                        if t1 == -1:  # op填充的-1不作扩展
                            continue
                        taking_set = copy.copy(node.taking_set)
                        taking_set.append(t1)
                        taking_set_w = copy.copy(node.taking_set_w)
                        if len(node.AAA) + len(node.ABC) == 4:
                            taking_set_w.append(6)
                        else:
                            taking_set_w.append(1)
                        T1 = copy.copy(jiangs)
                        T1.remove(t1)
                        child = Node_PH(take=t1, AAA=node.AAA, ABC=node.ABC, jiang=[t1, t1], T2=node.T2,
                                        T1=T1, raw=node.raw,
                                        taking_set=taking_set, taking_set_w=taking_set_w, king_num=node.king_num,
                                        fei_king=node.fei_king, baohuanyuan=False)
                        node.add_child(child=child)
                        self.expand_node(node=child)

        # 胡牌判断,存在将牌的前提下去判断是否胡牌
        elif len(node.AAA) + len(node.ABC)== 4:
            return

        # T3扩展
        else:
            # 当待扩展集合不为空时，使用该集合进行扩展
            if node.raw != []:
                tn = node.raw[-1]
                raw = copy.copy(node.raw)  # 深度搜索后面的节点会改变raw，回退可能导致前面的节点raw不正确，这里需要copy
                raw.pop()
                if type(tn) == list:  # 使用t2扩展t3
                    t2 = tn
                    for item in game_config.t2tot3_dict[str(t2)]:    #t2tot3_dict: {'[1, 1]': [[[1, 1], [1, 1, 1], [], 1, 6]]
                        if item[1][0] == item[1][1]:   #AA
                            AAA = MJ.deepcopy(node.AAA)
                            AAA.append(item[1])
                            ABC = node.ABC
                        else:#
                            AAA = node.AAA
                            ABC = MJ.deepcopy(node.ABC)
                            ABC.append(item[1])
                        if node.king_num > 0 and item[-2] == self.king_card:  # 宝还原,需要的牌和宝牌一样
                            child = Node_PH(take=-1, AAA=AAA, ABC=ABC, jiang=node.jiang, T2=node.T2,
                                              T1=node.T1, raw=raw, taking_set=node.taking_set, taking_set_w=node.taking_set_w,
                                              king_num=node.king_num-1,
                                              fei_king=node.fei_king, baohuanyuan=node.baohuanyuan)
                            node.add_child(child=child)
                            self.expand_node(node=child)

                        elif node.king_num > 0 and (0 in node.jiang):  # 宝牌补一张
                            child = Node_PH(take=0, AAA=AAA, ABC=ABC, jiang=node.jiang, T2=node.T2,
                                              T1=node.T1, raw=raw, taking_set=node.taking_set, taking_set_w=node.taking_set_w,
                                              king_num=node.king_num-1,
                                              fei_king=node.fei_king, baohuanyuan=False)
                            node.add_child(child=child)
                            self.expand_node(node=child)
                        else:  # 正常打法
                            taking_set = copy.copy(node.taking_set)
                            taking_set_w = copy.copy(node.taking_set_w)
                            taking_set.append(item[-2])
                            if item[-1] == 2:   #不能吃牌
                                taking_set_w.append(1)
                            else:
                                taking_set_w.append(item[-1])
                            child = Node_PH(take=item[-2], AAA=AAA, ABC=ABC, jiang=node.jiang, T2=node.T2,
                                              T1=node.T1, raw=raw, taking_set=taking_set, taking_set_w=taking_set_w,
                                              king_num=node.king_num,
                                              fei_king=node.fei_king, baohuanyuan=node.baohuanyuan)
                            node.add_child(child=child)
                            self.expand_node(node=child)
                # t1扩展为t3
                elif type(tn) == int:
                    t1 = tn
                    for item in game_config.t1tot3_dict[str(t1)]:   #t1tot3_dict: {'1': [[[1, 1, 1], [1, 1], [1, 6]], [[1, 2, 3], [2, 3], [1, 2]]], '2': [[[1, 2, 3], [1, 3], [1, 2]], [[2, 2, 2], [2, 2], [1, 6]], [[2, 3, 4], [3, 4],[1, 2]]]
                        flag2 = False
                        if node.king_num > 0:  # 用于处理宝还原
                            for card in item[1]:
                                if card == self.king_card:
                                    flag2 = True  # 宝还原标识
                                    raw_copy = copy.copy(raw)
                                    raw_copy.append(sorted([card, t1]))
                                    child = Node_PH(take=-1, AAA=node.AAA, ABC=node.ABC, jiang=node.jiang, T2=node.T2, T1=node.T1, raw=raw_copy,
                                                    taking_set=node.taking_set, taking_set_w=node.taking_set_w,
                                                    king_num=node.king_num - 1, fei_king=node.fei_king,
                                                    baohuanyuan=node.baohuanyuan)
                                    node.add_child(child=child)
                                    self.expand_node(node=child)
                        if flag2:  # 上述宝还原后不再继续扩展
                            continue

                        if item[0][0] == item[0][1]:
                            AAA = MJ.deepcopy(node.AAA)
                            AAA.append(item[0])
                            ABC = node.ABC
                        else:
                            AAA = node.AAA
                            ABC = MJ.deepcopy(node.ABC)
                            ABC.append(item[0])

                        if node.king_num >= 2:  # 宝牌有2张以上，直接补2张，即使其中有一张被作为宝还原也不影响
                            child = Node_PH(take=[0, 0], AAA=AAA, ABC=ABC,jiang=node.jiang, T2=node.T2, T1=node.T1,raw=raw,
                                            taking_set=node.taking_set, taking_set_w=node.taking_set_w,
                                            king_num=node.king_num - 2, fei_king=node.fei_king,
                                            baohuanyuan=False)
                            node.add_child(child=child)
                            self.expand_node(node=child)

                        elif node.king_num == 0:  # 宝数量为0 的处理
                            take = item[1]
                            take_w = item[-1]
                            taking_set = copy.copy(node.taking_set)
                            taking_set.extend(take)
                            taking_set_w = copy.copy(node.taking_set_w)
                            taking_set_w.extend(take_w)
                            child = Node_PH(take=take, AAA=AAA, ABC=ABC, jiang=node.jiang, T2=node.T2, T1=node.T1,raw=raw,
                                            taking_set=taking_set, taking_set_w=taking_set_w,
                                            king_num=node.king_num, fei_king=node.fei_king,
                                            baohuanyuan=node.baohuanyuan)
                            node.add_child(child=child)
                            self.expand_node(node=child)

                        elif node.king_num == 1:  # king_num=1 ,补一张牌
                            # 用1张宝牌
                            for i in range(len(item[1])):
                                card = item[1][i]
                                take = [0, card]

                                taking_set = copy.copy(node.taking_set)
                                taking_set.append(card)
                                taking_set_w = copy.copy(node.taking_set_w)
                                taking_set_w.append(1)

                                child = Node_PH(take=take, AAA=AAA, ABC=ABC, jiang=node.jiang, T2=node.T2, T1=node.T1,raw=raw,
                                                taking_set=taking_set, taking_set_w=taking_set_w,
                                                king_num=node.king_num - 1, fei_king=node.fei_king,
                                                baohuanyuan=False)
                                node.add_child(child=child)
                                self.expand_node(node=child)
                        else:
                            pass
                            # logger.error("node.king_num==%s", (node.king_num))
                else:
                    pass
                    # logger.error("tn Error")
            else:
                if node.T2 != []:  # 1、先扩展T2为T3
                    t2_sets = node.T2
                    T2 = copy.copy(node.T2)
                    # 生成待扩展集合
                    for t2_set in itertools.combinations(t2_sets, min(4 - len(node.AAA) - len(node.ABC),len(t2_sets))):
                        node.T2 = copy.copy(T2)
                        node.raw = list(t2_set)
                        for t2 in node.raw:
                            node.T2.remove(t2)
                        self.expand_node(node=node)
                #  生成T1扩展T3集合
                elif node.T1 != []:
                    # bug修复，若是只有-1会出错，爆栈了，
                    if len(node.T1) == 1 and node.T1[0] == -1:
                        return
                    t1_sets = copy.deepcopy(node.T1)
                    if -1 in t1_sets:
                        t1_sets.remove(-1)     # 当这里移除时 [] 剩下这个，可能会造成读脏数据
                    T1 = copy.deepcopy(node.T1)
                    for t1_set in itertools.combinations(t1_sets, min(4 - len(node.AAA) - len(node.ABC),len(t1_sets))):
                        node.T1 = copy.copy(T1)
                        node.raw = list(t1_set)
                        for t1 in node.raw:
                            node.T1.remove(t1)
                        self.expand_node(node=node)

    def generate_tree(self):
        """
        生成树
        :return: None
        """
        kz = []
        sz = []
        # 将副露加入到节点的AAA和ABC状态中
        for t3 in self.suits:
            if t3[0] == t3[1]:
                kz.append(t3)
            else:
                sz.append(t3)
        # 使用拆分组合生成树
        for cs in self.combination_sets:
            # print(cs)
            root = Node_PH(take=None, AAA=cs[0] + kz, ABC=cs[1] + sz, jiang=[], T2=cs[2] + cs[3], T1=cs[-1], raw=[],
                           taking_set=[], taking_set_w=[], king_num=self.king_num,
                           fei_king=self.fei_king, baohuanyuan=False)
            # 每一棵树都存储到树集合中
            self.tree_dict.append(root)
            self.expand_node(node=root)

    def cal_score(self, node):
        """
        节点评估值计算模块
        :param node:
        :return: float 评估值
        """
        value = 1
        if node.taking_set_w != []:
            hu_ph_taking_cards = []
            # 上饶麻将中胡牌需要自摸，获取权重为1。这里将具有最小获取权重的牌的权重置为1.是一种权重最大化的处理.todo 可以尝试其他的处理
            # node.taking_set_w[node.taking_set_w.index(min(node.taking_set_w))]=1
            for i in range(len(node.taking_set)):
                card = node.taking_set[i]
                if card == 0:  # 宝吊的任意牌,获取概率为1
                    taking_rate = 1.0
                    hu_ph_taking_cards.append({"任意牌": sum(game_config.LEFT_NUM)})
                else:  # 其他牌的获取概率计算
                    hu_ph_taking_cards.append({MJ.mapToName(card): game_config.LEFT_NUM[MJ.convert_hex2index(card)]})

                    taking_rate = game_config.T_SELFMO[MJ.convert_hex2index(card)]
                    if not any(MJ.mapToName(card) in map for map in game_config.commonInfo.hu_PH_taking_cards):
                        game_config.commonInfo.hu_PH_taking_cards.update(
                            {MJ.mapToName(card): game_config.LEFT_NUM[MJ.convert_hex2index(card)]})
                value *= taking_rate*node.taking_set_w[i]  # todo 需要结合其他玩家打出这张牌的概率来计算，将获取权重具体化

        # 摸牌概率修正，当一张牌被重复获取时，T_selfmo修改为当前数量占未出现牌数量的比例
        taking_set = list(set(node.taking_set))
        taking_set_num = [node.taking_set.count(i) for i in taking_set]
        for i in range(len(taking_set_num)):
            n = taking_set_num[i]
            j = 0
            while n > 1:
                j += 1
                index = MJ.convert_hex2index(taking_set[i])
                if game_config.LEFT_NUM[index] >= n:
                    value *= float(game_config.LEFT_NUM[index]-j) / game_config.LEFT_NUM[index]
                else:  # 摸牌数超过了剩余数，直接舍弃
                    value = 0
                    return value
                n -= 1

        # fan计算
        fan = Fan_PH(kz=node.AAA, sz=node.ABC, jiang=node.jiang, fei_king=node.fei_king,
                  using_king=self.king_num + self.fei_king - node.fei_king,
                  baohuanyuan=node.baohuanyuan).fanDetect()
        # 单吊翻倍
        if len(self.suits) == 4:
            fan *= 2
        score = fan * value
        #print('PH',fan,value)
        return score

    def calculate_path_expectation(self, node):
        """
        计算整条路径的上的评估值，并将其赋予为所有出牌的评估值
        :param node:
        :return:
        """
        # 深度搜索。搜索胡牌的叶子节点
        if len(node.AAA) + len(node.ABC) == 4 and node.jiang != []:  #胡牌
            self.node_num += 1
            discard_set = []  # 出牌集合
            # 计算没有使用的飞宝，将其加入到出牌中
            for i in range(node.fei_king - self.fei_king):
                discard_set.append(self.king_card)
                break
            # 将没有使用的T2加入到出牌中
            for t2 in node.T2:
                discard_set.extend(t2)
            discard_set.extend(node.T1)
            taking_set_sorted = sorted(node.taking_set)
            taking_set_lable = str(taking_set_sorted)  #转化为str可以加快查找
            if discard_set != []:
                score = self.cal_score(node=node)  # 放到外面统一计算，减少耗时
            else:
                return
            # todo 这种按摸牌的评估方式是否唯一准确
            for card in list(set(discard_set)):
                if card not in self.discard_state.keys():  #没有就新建一个空的
                    self.discard_state[card] = [[], []]
                if taking_set_lable not in self.discard_state[card][0]:
                    self.discard_state[card][0].append(taking_set_lable)
                    self.discard_state[card][-1].append(score)
                else:  #score取最大的
                    index = self.discard_state[card][0].index(taking_set_lable)
                    if score > self.discard_state[card][-1][index]:
                        self.chang_num += 1
                        self.discard_state[card][-1][index] = score

        elif node.children != []:
            for child in node.children:
                self.calculate_path_expectation(node=child)

    def get_discard_score(self):
        """
        总接口。获取出牌的评估值
        :return: dict. 出牌的评估值集合
        """
        # t1 = time.time()
        self.generate_tree()
        # t2 = time.time()
        for root in self.tree_dict:
            self.calculate_path_expectation(root)
        # t3 = time.time()
        # print ("tree time:",t2 - t1, "value time:",t3 - t2)
        state_num = 0
        for discard in self.discard_state.keys():
            if discard not in self.discard_score.keys():
                self.discard_score[discard] = 0
            self.discard_score[discard] = sum(self.discard_state[discard][-1])
            state_num += len(self.discard_state[discard][-1])

        MJ.filter_zero_prob(self.discard_state)

        for discard in self.discard_state:
            if discard == -1:
                continue
            if discard not in self.hand:
                continue
            # 1) 二维名字组合（保留 0 → "任意牌"）
            ph_take_cards_comb = [
                [MJ.mapToName(c) if c != 0 else "任意牌"
                 for c in MJ.str_to_int_list(group_str)]
                for group_str in self.discard_state[discard][0]
            ]
            game_config.cardInfo[discard].ph_take_cards_comb = ph_take_cards_comb

            # 2) 统计出现次数：忽略 "任意牌"
            name_counter = Counter(
                name for group in ph_take_cards_comb
                for name in group
                if name != "任意牌"
            )
            total_comb = len(ph_take_cards_comb)
            threshold = max(1, int(total_comb * 0.30))

            # 3) 关键牌：排除 "任意牌"
            key_cards = {
                name: game_config.LEFT_NUM[MJ.convert_hex2index(MJ.nameToMap(name))]
                for name, cnt in name_counter.items()
                if cnt >= threshold
            }
            game_config.cardInfo[discard].ph_take_cards = key_cards
            game_config.cardInfo[discard].ph_valid_cards_cnt = sum(key_cards.values())

        return self.discard_score


'''
番数计算类  
'''
class Fan_PH():
    def __init__(self, kz, sz, jiang, fei_king=0, using_king=0, baohuanyuan=False):
        """
        初始化类变量
        :param kz: 刻子
        :param sz: 顺子
        :param jiang: 将
        :param node: 待检测的结点
        :param fei_king: 飞宝数
        """
        self.kz = kz
        self.sz = sz
        self.jiang = jiang
        self.fei_king = fei_king
        self.using_king = using_king
        self.baohuanyuan = baohuanyuan
        self.mul = 2

    # 碰碰胡，飘胡
    def pengPengHu(self):
        """
        碰碰胡检测
        是否刻子树数达到４个
        :return: bool
        """
        if len(self.kz)== 4:
            # if self.usingKing==0:
            return True
        else:
            return False

    def is_hun(self):
        """
        判断胡牌时，是否是不依赖赖子牌
        :return: boolean
        """
        return self.using_king == 0


    def fanDetect(self):
        """
        番数计算
        基础分４分，通过调用上述的番种检测来增加基础分
        :return: int 番数
        """
        # 基础分判定
        carry = 0
        # 番
        score = 0
        if self.pengPengHu():
            # print "0"
            score += 4
        # # 宝还原　x2
        if self.is_hun():
            carry +=5
            score += 2
        return 2 ** score + carry



'''
平胡类，相关处理方法
分为手牌拆分模块sys_info，评估cost,出牌决策，吃碰杠决策等部分
'''
class PingHu:
    '''
    平胡类模块
    '''

    def __init__(self, cards, suits, king_card,king_card_second,fei_king=0,padding=[]):
        """
        类变量初始化
        :param cards: 手牌　
        :param suits:副露
        :param king_card:宝牌
        :param king_card_second: 副精
        :param fei_king:飞宝数
        :param padding: 用于填充计算操作牌-1
        """
        cards.sort()
        self.cards = cards
        self.suits = suits
        self.kingCard = king_card
        self.king_card_second = king_card_second
        self.fei_king=fei_king
        self.padding=padding
        self.kingNum = cards.count(king_card) + cards.count(king_card_second)


    @staticmethod
    def split_type_s(cards=None):
        """
        功能：手牌花色分离，将手牌分离成万条筒字各色后输出
        :param cards: 手牌　[]
        :return: 万,条,筒,字　[],[],[],[]
        """
        if cards is None:
            cards = []
        cards_wan = []
        cards_tiao = []
        cards_tong = []
        cards_zi = []
        for card in cards:
            if card & 0xF0 == 0x00:
                cards_wan.append(card)
            elif card & 0xF0 == 0x10:
                cards_tiao.append(card)
            elif card & 0xF0 == 0x20:
                cards_tong.append(card)
            elif card & 0xF0 == 0x30:
                cards_zi.append(card)
        return cards_wan, cards_tiao, cards_tong, cards_zi

    @staticmethod
    def get_effective_cards(dz_set=None):
        """
        获取有效牌
        :param dz_set: 搭子集合 list [[]]
        :return: 有效牌 list []
        """
        if dz_set is None:
            dz_set = []
        effective_cards = []
        for dz in dz_set:
            if len(dz) == 1:
                effective_cards.append(dz[0])
            elif dz[1] == dz[0]:
                effective_cards.append(dz[0])
            elif dz[1] == dz[0] + 1:
                if int(dz[0]) & 0x0F == 1:
                    effective_cards.append(dz[0] + 2)
                elif int(dz[0]) & 0x0F == 8:
                    effective_cards.append((dz[0] - 1))
                else:
                    effective_cards.append(dz[0] - 1)
                    effective_cards.append(dz[0] + 2)
            elif dz[1] == dz[0] + 2:
                effective_cards.append(dz[0] + 1)
        effective_cards = set(effective_cards)  # set 和list的区别？
        return list(effective_cards)

    @staticmethod
    def get_effective_cards_2(dz_set=None):
        """
        获取字牌搭子有效牌   字牌
        :param dz_set: 搭子集合 list [[]]
        :return: 有效牌 list []
        """
        if dz_set is None:
            dz_set = []
        effective_cards = []
        for dz in dz_set:
            zi = [49, 50, 51, 52]
            jian = [53, 54, 55]
            if len(dz) == 1:
                effective_cards.append(dz[0])
            elif dz[1] == dz[0]:
                effective_cards.append(dz[0])
            elif dz[0] <= 52 and dz[1] <= 52:
                for card in dz:
                    zi.remove(card)
                effective_cards.append(zi[0])
                effective_cards.append(zi[1])
            elif dz[0] > 52 and dz[1] > 52:
                for card in dz:
                    jian.remove(card)
                effective_cards.append(jian[0])
        effective_cards = set(effective_cards)  # set 和list的区别？
        return list(effective_cards)

    # 判断３２Ｎ是否存在于ｃａｒｄｓ中
    @staticmethod
    def in_cards(t32=None, cards=None):
        """
        判断３２Ｎ是否存在于ｃａｒｄｓ中
        :param t32: ３Ｎ或2N组合牌
        :param cards: 本次判断的手牌
        :return: bool
        """
        if t32 is None:
            t32 = []
        if cards is None:
            cards = []
        for card in t32:
            if card not in cards:
                return False
        return True

    @staticmethod
    def get_32N(cards=[]):
        """
        功能：计算所有存在的手牌的３Ｎ与２Ｎ的集合，例如[3,4,5]　，将得到[[3,4],[3,5],[4,5],[3,4,5]]
        思路：为减少计算量，对长度在12张以上的单花色的手牌，当存在顺子时，不再计算搭子
        :param cards: 手牌　[]
        :return: 3N与2N的集合　[[]]
        """
        cards.sort()
        kz = []
        sz = []
        aa = []
        ab = []
        ac = []
        lastCard = 0
        # 对长度在12张以上的单花色的手牌，当存在顺子时，不再计算搭子
        if True:
            for card in cards:
                if card == lastCard:
                    continue
                else:
                    lastCard = card
                if cards.count(card) >= 3:
                    kz.append([card, card, card])
                if cards.count(card) >= 2:
                    aa.append([card, card])
                if card + 1 in cards and card + 2 in cards:
                    sz.append([card, card + 1, card + 2])
                else:
                    if card + 1 in cards:
                        ab.append([card, card + 1])
                    if card + 2 in cards:
                        ac.append([card, card + 2])
        return kz + sz + aa + ab + ac


    @staticmethod
    def get_32N_2(cards=[]):
        """
        功能：计算所有存在的字牌手牌的３Ｎ与２Ｎ的集合，中发白成顺的情况
        思路：为减少计算量，对长度在12张以上的单花色的手牌，当存在顺子时，不再计算搭子
        :param cards: 手牌　[]
        :return: 3N与2N的集合　[[]]
        """
        cards.sort()
        kz = []
        sz = []
        aa = []
        ab = []
        lastCard = 0
        # 对长度在12张以上的单花色的手牌，当存在顺子时，不再计算搭子
        for card in cards:
            if card == lastCard:
                continue
            else:
                lastCard = card
            if cards.count(card) >= 3:
                kz.append([card, card, card])
            if cards.count(card) >= 2:
                aa.append([card, card])

        if 49 in cards and 50 in cards and 51 in cards:
            sz.append([49, 50, 51])
        if 49 in cards and 50 in cards and 52 in cards:
            sz.append([49, 50, 52])
        if 49 in cards and 51 in cards and 52 in cards:
            sz.append([49, 51, 52])
        if 50 in cards and 51 in cards and 52 in cards:
            sz.append([50, 51, 52])
        if 53 in cards and 54 in cards and 55 in cards:
            sz.append([53, 54, 55])

        if 49 in cards and 50 in cards:
            ab.append([49, 50])
        if 49 in cards and 51 in cards:
            ab.append([49, 51])
        if 49 in cards and 52 in cards:
            ab.append([49, 52])
        if 50 in cards and 51 in cards:
            ab.append([50, 51])
        if 50 in cards and 52 in cards:
            ab.append([50, 52])
        if 51 in cards and 52 in cards:
            ab.append([51, 52])
        if 53 in cards and 54 in cards:
            ab.append([53, 54])
        if 53 in cards and 55 in cards:
            ab.append([53, 55])
        if 54 in cards and 55 in cards:
            ab.append([54, 55])


        return kz + sz + aa + ab


    def extract_32N(self, cards=[], t32_branch=[], t32_set=[]):
        """
        功能：递归计算手牌的所有组合信息，并存储在t32_set，
        思路: 每次递归前检测是否仍然存在３２N的集合,如果没有则返回出本此计算的结果，否则在手牌中抽取该３２N，再次进行递归
        :param cards: 手牌
        :param t32_branch: 本次递归的暂存结果
        :param t32_set: 所有组合信息
        :return: 结果存在t32_set中
        """
        if len(cards) != 0 and cards[0] >= 0x35:    # 中发白成顺
            t32N = self.get_32N_2(cards=cards)
        else:
            t32N = self.get_32N(cards=cards)
        #print(t32N)

        if len(t32N) == 0:
            t32_set.extend(t32_branch)
            # t32_set.extend([cards])
            t32_set.append(0)
            t32_set.extend([cards])
        else:
            for t32 in t32N:
                if self.in_cards(t32=t32, cards=cards):
                    cards_r = copy.copy(cards)
                    for card in t32:
                        cards_r.remove(card)
                    t32_branch.append(t32)
                    self.extract_32N(cards=cards_r, t32_branch=t32_branch, t32_set=t32_set)
                    if len(t32_branch) >= 1:
                        t32_branch.pop(-1)


    def extract_32N_zi(self, cards=[], t32_branch=[], t32_set=[]):
        """
        功能：递归计算字牌的所有组合信息，并存储在t32_set，
        思路: 每次递归前检测是否仍然存在３２N的集合,如果没有则返回出本此计算的结果，否则在手牌中抽取该３２N，再次进行递归
        :param cards: 字牌
        :param t32_branch: 本次递归的暂存结果
        :param t32_set: 所有组合信息
        :return: 结果存在t32_set中
        """
        t32N = self.get_32N_2(cards=cards)
        if len(t32N) == 0:
            t32_set.extend(t32_branch)
            # t32_set.extend([cards])
            t32_set.append(0)
            t32_set.extend([cards])
        else:
            for t32 in t32N:
                if self.in_cards(t32=t32, cards=cards):
                    cards_r = copy.copy(cards)
                    for card in t32:
                        cards_r.remove(card)
                    t32_branch.append(t32)
                    self.extract_32N_zi(cards=cards_r, t32_branch=t32_branch, t32_set=t32_set)
                    if len(t32_branch) >= 1:
                        t32_branch.pop(-1)

    def tree_expand(self, cards):
        """
        功能：对extract_32N计算的结果进行处理同一格式，计算万条筒花色的组合信息
        思路：对t32_set的组合信息进行格式统一，分为[kz,sz,aa,ab,xts,leftCards]保存，并对划分不合理的地方进行过滤，例如将３４５划分为35,4为废牌的情况
        :param cards: cards [] 万条筒其中一种花色手牌
        :return: allDeWeight　[kz,sz,aa,ab,xts,leftCards] 去除不合理划分情况的组合后的组合信息
        """
        all = []
        t32_set = []
        self.extract_32N(cards=cards, t32_branch=[], t32_set=t32_set)
        #print("t32",t32_set)
        kz = []
        sz = []
        t2N = []
        aa = []
        length_t32_set = len(t32_set)
        i = 0
        # for i in range(len(t32_set)):
        while i < length_t32_set:
            t = t32_set[i]
            flag = True  # 本次划分是否合理
            if t != 0:
                if len(t) == 3:
                    if t[0] == t[1]:
                        kz.append(t)
                    else:
                        sz.append(t)  # print (sub)
                elif len(t) == 2:
                    if t[1] == t[0]:
                        aa.append(t)
                    else:
                        t2N.append(t)

            else:
                '修改，使计算时间缩短'
                leftCards = t32_set[i + 1]
                efc_cards = self.get_effective_cards(dz_set=t2N)  # t2N中不包含ａａ
                # 去除划分不合理的情况，例如345　划分为34　或35等，对于333 划分为33　和3的情况，考虑有将牌的情况暂时不做处理
                for card in leftCards:
                    if card in efc_cards:
                        flag = False
                        break

                if flag:
                    all.append([kz, sz, aa, t2N, 0, leftCards])
                kz = []
                sz = []
                aa = []
                t2N = []
                i += 1
            i += 1

        allSort = []  # 给每一个元素排序
        allDeWeight = []  # 排序去重后

        for e in all:
            for f in e:
                if f == 0:  # 0是xts位，int不能排序
                    continue
                else:
                    f.sort()
            allSort.append(e)

        for a in allSort:
            if a not in allDeWeight:
                allDeWeight.append(a)

        allDeWeight = sorted(allDeWeight, key=lambda k: (len(k[0]), len(k[1]), len(k[2])), reverse=True)  # 居然可以这样排序！！
        return allDeWeight

    @staticmethod
    def zi_expand(cards=[]):
        """
        功能：计算字牌组合信息
        思路：字牌组合信息需要单独计算，因为有字顺子，迭代计算出各张字牌的２Ｎ和３Ｎ的情况，由于某些情况下，可能只会需要ａａ作为将牌的情况，同时需要刻子和ａａ的划分结果
        :param cards: 字牌手牌
        :return: ziBranch　字牌的划分情况　[kz,sz,aa,ab,xts,leftCards]
        """
        cardList = []
        for i in range(7):
            cardList.append([])
        ziCards = [0x31, 0x32, 0x33, 0x34, 0x35, 0x36, 0x37]
        for card in ziCards:
            index = (card & 0x0f) - 1
            # print(index)

            if cards.count(card) == 4:
                # 此结构为[3N,2N,leftCards]
                cardList[index].append([[[card, card, card]], [], [], [], 0, [card]])
            elif cards.count(card) == 3:
                cardList[index].append([[[card, card, card]], [], [], [], 0, []])
                cardList[index].append([[], [], [[card, card]], [], 0, [card]])
            elif cards.count(card) == 2:

                cardList[index].append([[], [], [[card, card]], [], 0, []])
            elif cards.count(card) == 1:
                cardList[index].append([[], [], [], [], 0, [card]])
            else:
                cardList[index].append([[], [], [], [], 0, []])

        ziBranch = []
        for c1 in cardList[0]:
            for c2 in cardList[1]:
                for c3 in cardList[2]:
                    for c4 in cardList[3]:
                        for c5 in cardList[4]:
                            for c6 in cardList[5]:
                                for c7 in cardList[6]:
                                    branch = []
                                    for n in range(6):
                                        branch.append(c1[n] + c2[n] + c3[n] + c4[n] + c5[n] + c6[n] + c7[n])
                                    ziBranch.append(branch)
        return ziBranch


    def zi_expand_sunzi(self,cards=[]):
        all = []
        t32_set = []
        # self.extract_32N(cards=cards, t32_branch=[], t32_set=t32_set)
        self.extract_32N_zi(cards=cards, t32_branch=[], t32_set=t32_set)
        # print("t32",t32_set)
        kz = []
        sz = []
        t2N = []
        aa = []
        length_t32_set = len(t32_set)
        i = 0
        # for i in range(len(t32_set)):
        while i < length_t32_set:
            t = t32_set[i]
            flag = True  # 本次划分是否合理
            if t != 0:
                if len(t) == 3:
                    if t[0] == t[1]:
                        kz.append(t)
                    else:
                        sz.append(t)  # print (sub)
                elif len(t) == 2:
                    if t[1] == t[0]:
                        aa.append(t)
                    else:
                        t2N.append(t)

            else:
                '修改，使计算时间缩短'
                leftCards = t32_set[i + 1]
                efc_cards = self.get_effective_cards_2(dz_set=t2N)  # t2N中不包含ａａ
                # 去除划分不合理的情况，例如345　划分为34　或35等，对于333 划分为33　和3的情况，考虑有将牌的情况暂时不做处理
                for card in leftCards:
                    if card in efc_cards:
                        flag = False
                        break

                if flag:
                    all.append([kz, sz, aa, t2N, 0, leftCards])
                kz = []
                sz = []
                aa = []
                t2N = []
                i += 1
            i += 1
        allSort = []  # 给每一个元素排序
        allDeWeight = []  # 排序去重后
        for e in all:
            for f in e:
                if f == 0:  # 0是xts位，int不能排序
                    continue
                else:
                    f.sort()
            allSort.append(e)

        for a in allSort:
            if a not in allDeWeight:
                allDeWeight.append(a)

        allDeWeight = sorted(allDeWeight, key=lambda k: (len(k[0]), len(k[1]), len(k[2])), reverse=True)  # 居然可以这样排序！！
        return allDeWeight

    def pinghu_CS2(self, cards=[], suits=[], t1=[]):
        """
        功能：综合计算手牌的组合信息
        思路：对手牌进行花色分离后，单独计算出每种花色的组合信息　，再将其综合起来，计算每个组合向听数，最后输出最小向听数及其加一的组合
        :param cards: 手牌
        :param suits: 副露
        :param left_num: 剩余牌
        :param kingCard: 宝牌
        :return: 组合信息
        """
        # 去除宝牌计算信息，后面出牌和动作决策再单独考虑宝牌信息
        if not cards:
            cards = self.cards
            suits = self.suits
        RM_King = copy.copy(cards)
        kingNum = 0
        if self.kingCard is not None:
            king_first_cnt = cards.count(self.kingCard)
            for i in range(king_first_cnt):
                RM_King.remove(self.kingCard)
            kingNum += king_first_cnt
        if self.king_card_second is not None:
            king_first_cnt = cards.count(self.king_card_second)
            for i in range(king_first_cnt):
                RM_King.remove(self.king_card_second)
            kingNum += king_first_cnt

        # 初始化
        for card in cards:
            if card not in game_config.cardInfo.keys():
                game_config.cardInfo[card] = CardInfo.CardInfo(MJ.mapToName(card))
                game_config.cardInfo[card].penged_probability = game_config.LEFT_NUM[MJ.convert_hex2index(card)]
                if card == self.kingCard:
                    game_config.cardInfo[card].is_first_king_card = True
                if card == self.king_card_second:
                    game_config.cardInfo[card].is_second_king_card = True



        # 花色分离
        wan, tiao, tong, zi = self.split_type_s(RM_King)
        wan_expd = self.tree_expand(cards=wan)
        tiao_expd = self.tree_expand(cards=tiao)
        tong_expd = self.tree_expand(cards=tong)
        zi_expd = self.zi_expand_sunzi(cards=zi)

        all = []
        for i in wan_expd:
            for j in tiao_expd:
                for k in tong_expd:
                    for z in zi_expd:
                        branch = []
                        # 将每种花色的4个字段合并成一个字段
                        for n in range(6):
                            branch.append(i[n] + j[n] + k[n] + z[n])
                        branch[-1]+=self.padding+t1
                        all.append(branch)
        # print(all)
        # 将获取概率为０的组合直接丢弃到废牌中 todo 由于有宝，这里也可能会被宝代替
        # 移到了出牌决策部分处理
        if self.kingNum <= 1:#这里只考虑出牌、宝做宝吊的情况aa
            for a in all:
                for i in range(len(a[3]) -1, -1, -1):
                    ab = a[3][i]
                    if(ab[0] > 0x34):
                        efc = self.get_effective_cards_2([ab])
                    else:
                        efc = self.get_effective_cards([ab])
                    if sum([game_config.LEFT_NUM[MJ.convert_hex2index(e)] for e in efc]) == 0:
                        a[3].remove(ab)
                        a[-1].extend(ab)
                        # logger.info("remove rate 0 ab,%s,%s,%s,a=%s",self.cards,self.suits,self.kingCard,a)

        # 计算向听数
        # 计算拆分组合的向听数
        all = MJ.cal_xts(all, suits, kingNum)
        # print('all:',all)

        # 获取向听数最小的all分支
        min_index = 0
        for i in range(len(all)):
            if all[i][4] > all[0][4]:  # xts+１以下的组合
                min_index = i
                break

        if min_index == 0:  # 如果全部都匹配，则min_index没有被赋值，将min_index赋予ａｌｌ长度
            min_index = len(all)

        all = all[:min_index]

        # 先准备一个通用的小工具函数
        def add_unique(lst, new_item):
            """把 new_item 当作整体元素去重后追加到 lst"""
            if new_item not in lst:
                lst.append(new_item)

        name = {1: '一万', 2: '二万', 3: '三万', 4: '四万', 5: '五万', 6: '六万', 7: '七万', 8: '八万', 9: '九万',
                17: '一条', 18: '二条', 19: '三条', 20: '四条', 21: '五条', 22: '六条', 23: '七条', 24: '八条',
                25: '九条',
                33: '一筒', 34: '二筒', 35: '三筒', 36: '四筒', 37: '五筒', 38: '六筒', 39: '七筒', 40: '八筒',
                41: '九筒',
                49: '东风', 50: '西风', 51: '南风', 52: '北风', 53: '红中', 54: '白板', 55: '发财'}

        for zh in all:
            for kz in zh[0]:
                card_key = kz[0]
                game_config.cardInfo[card_key].is_kezi = True
                add_unique(
                    game_config.cardInfo[card_key].kz,
                    [MJ.mapToName(c) for c in kz]
                )
            # ========== 处理顺子 ==========
            for sz in zh[1]:
                for card in sz:
                    game_config.cardInfo[card].is_shunzi = True
                    add_unique(
                        game_config.cardInfo[card].sz,
                        [MJ.mapToName(c) for c in sz]
                    )

            # ========== 处理将 ==========
            for jiangs in zh[2]:
                card_key = jiangs[0]
                game_config.cardInfo[card_key].is_jiang = True
                add_unique(
                    game_config.cardInfo[card_key].jiangs,
                    [MJ.mapToName(c) for c in jiangs]
                )

            # 处理搭子
            for dz in zh[3]:
                dz_info = []
                sz_groups = []  # 改为存储顺子组，每组3张牌

                for card in dz:
                    dz_info.append(MJ.mapToName(card))
                card0, card1 = dz[0], dz[1]

                # ==================== 字牌特殊处理 ====================
                # 检查是否为风牌（东南西北 49-52）
                if 49 <= card0 <= 52 and 49 <= card1 <= 52:
                    if card1 - card0 == 1:
                        # 如：东南(49,50)、南西(50,51)、西北(51,52)
                        if card0 - 1 >= 49:  # 可以组成 [东,南,西] 类型的顺子（左边有牌）
                            sz_groups.append([card0 - 1, card0, card1])
                        if card1 + 1 <= 52:  # 可以组成 [南,西,北] 类型的顺子（右边有牌）
                            sz_groups.append([card0, card1, card1 + 1])
                    elif card1 - card0 == 2:
                        # 如：东西(49,51)缺南、南北(50,52)缺西
                        sz_groups.append([card0, card0 + 1, card1])

                # 检查是否为箭牌（中发白 53-55）
                elif 53 <= card0 <= 55 and 53 <= card1 <= 55:
                    # 中发白任意两张差值在1或2时，均可组成 [中,发,白]
                    if card1 - card0 in [1, 2]:
                        sz_groups.append([53, 54, 55])

                # ==================== 原数牌处理逻辑（万、条、筒） ====================
                else:
                    if card1 - card0 == 1:
                        # 检查左边是否可以组成顺子
                        if card0 - 1 in name.keys():
                            left_sz = [card0 - 1, card0, card1]
                            sz_groups.append(left_sz)
                        # 检查右边是否可以组成顺子
                        if card1 + 1 in name.keys():
                            right_sz = [card0, card1, card1 + 1]
                            sz_groups.append(right_sz)
                    elif card1 - card0 == 2:
                        middle_sz = [card0, card1 - 1, card1]
                        sz_groups.append(middle_sz)

                # 构建顺子描述字符串（后续逻辑保持不变）
                if sz_groups:
                    # 将顺子组转为名称
                    sz_groups_names = []
                    for group in sz_groups:
                        group_names = [MJ.mapToName(card) for card in group]
                        sz_groups_names.append(f"[{'，'.join(group_names)}]")

                    # 构建最终描述
                    sz_info = f"搭子`[{'，'.join(dz_info)}]`，可构成顺子`{''.join(sz_groups_names)}`"

                    # 对搭子中的每个单张牌作为key
                    for card in dz:
                        if card in name:
                            card_name = MJ.mapToName(card)
                            # 检查是否已有该key
                            if card_name in game_config.commonInfo.hu_PH_N2_dz:
                                # 检查这个顺子信息是否已经存在
                                if sz_info not in game_config.commonInfo.hu_PH_N2_dz[card_name]:
                                    game_config.commonInfo.hu_PH_N2_dz[card_name] += f"；{sz_info}"
                            else:
                                game_config.commonInfo.hu_PH_N2_dz[card_name] = sz_info

        #处理向听数为0时的情况，需要从中依次选择一张牌作为t1
        if all[0][-2] == 0 and all[0][-1] == []:
            all = []
            for card in list(set(cards)):
                cards_ = copy.copy(cards)
                cards_.remove(card)
                all += self.pinghu_CS2(cards=cards_, suits=suits, t1=[card])
        return all

    def left_card_weight(self, card, left_num, need_jiang=False):
        """
        功能：对废牌组合中的每张废牌进行评估，计算其成为３Ｎ的概率
        思路：每张牌能成为３N的情况可以分为先成为搭子，在成为３Ｎ２步，成为搭子的牌必须自己摸到，而成为kz,sz可以通过吃碰。刻子为获取２张相同的牌，顺子为其邻近的２张牌
        :param card: 孤张牌
        :param left_num: 剩余牌
        :return: 评估值
        """
        # if self.remainNum==0:
        #     remainNum=1
        # else:
        #     remainNum = self.remainNum
        # remainNum = 1
        i = MJ.convert_hex2index(card)

        if need_jiang:
            return left_num[i]
        # d_w = 0

        # if left_num[i] == self.remainNum:
        #     sf = float(self.leftNum[i])
        # else:
        #     sf = float(left_num[i]) / remainNum * float((left_num[i] - 1)) / remainNum * 6

        if left_num[i] > 1:
            aa = left_num[i] * (left_num[i] - 1) * 4
        else:
            aa = left_num[i]
        if card >= 0x31:  # kz概率
            # todo if card == fengwei:
            # if card >= 0x35 and left_num[i] >= 2:
            #     d_w = left_num[i] * left_num[i] * 2  # bug 7.22 修正dw-d_w
            # else:
            d_w = aa  # 7.22 １６:３５ 去除字牌
        elif card % 16 == 1:  # 11＋２3
            d_w = aa + left_num[i + 1] * left_num[i + 2] * 2
        elif card % 16 == 2:  # 22+13+3(14)+43   222 123 234
            d_w = aa + left_num[i - 1] * left_num[i + 1] * 2 + left_num[i + 1] * left_num[i + 2] * 2
        elif card % 16 == 8:  # 888 678 789
            d_w = aa + left_num[i - 2] * left_num[i - 1] * 2 + left_num[i - 1] * left_num[i + 1] * 2
        elif card % 16 == 9:  # 999 789
            d_w = aa + left_num[i - 2] * left_num[i - 1] * 2
        # 删除多添加的×２
        else:  # 555 345 456 567
            # print (left_num)
            d_w = aa + left_num[i - 2] * left_num[i - 1] * 2 + left_num[i - 1] * left_num[i + 1] * 2 + left_num[i + 1] * \
                                                                                                       left_num[
                                                                                                           i + 2] * 2
        # if card<=0x31:
        #     if (card%0x0f==3 or card %0x0f==7): #给金3银7倍数
        #         d_w*=1.5
        #     elif card%0x0f==5:
        #         d_w*=1.2
        print("i=", i, d_w)
        return d_w



