import time

from utils import CommonInfo


class GameConfig:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls, *args, **kwargs)
        return cls._instance

    def __init__(self):
        if getattr(self, "initialized", False):
            return

        self.initialized = True
        self.w_type = 0
        self.HUA = 0

        import lib_MJ as MJ

        self.t3Set = MJ.get_t3info()
        self.t2Set, self.t2Efc, self.efc_t2index = MJ.get_t2info()
        self.t1tot3_dict = MJ.t1tot3_info()
        self.t2tot3_dict = MJ.t2tot3_info()

        self.reset_runtime_state()

    def reset_runtime_state(self):
        self.TIME_START = time.time()
        self.ROUND = 0
        self.KING_CARD = 0
        self.KING_CARD_SECOND = 0
        self.REMAIN_NUM = 144
        self.T_SELFMO = [0.0] * 34
        self.LEFT_NUM = [0] * 34
        self.PH_xts = 14
        self.JY_xts = 14
        self.SSL_xts = 14
        self.QD_xts = 14
        self.recommended_hu_types_ting = []
        self.commonInfo = CommonInfo.CommonInfo()
        self.cardInfo = None
        self.opInfo = None
