import logging
import time
from collections import defaultdict
from datetime import datetime
from logging.handlers import RotatingFileHandler

from flask import Flask, request, jsonify
import numpy as np

import recommend_service

# 全局统计数据
# i = 0

app = Flask(__name__)

# # 配置日志记录，设置日志文件最大大小和备份数量
# log_filename = f"./log/app_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
# handler = RotatingFileHandler(log_filename, maxBytes=10 * 1024 * 1024, backupCount=5)
# # 10MB 的日志文件大小上限，备份数量为 5
# formatter = logging.Formatter('%(asctime)s %(levelname)s %(name)s %(threadName)s : %(message)s')
# handler.setFormatter(formatter)
# handler.setLevel(logging.INFO)
#
# app.logger.addHandler(handler)
# app.logger.setLevel(logging.INFO)

player_stats = [defaultdict(int) for _ in range(4)]
player_kinds = [defaultdict(int) for _ in range(4)]

# 初始化全局统计字典
cnt = 0
win_player_position_count = {0: 0, 1: 0, 2: 0, 3: 0, -1: 0}
win_point = [0, 0, 0, 0]
win_win_point = [0, 0, 0, 0]
win_type = {}
step_times = []


# 李三廋模型
# model = ai_recommend._load_model("./checkpoint/99model.pt", 1)


def convert_single_quotes_to_double_quotes(json_str):
    # 将单引号替换为双引号
    json_str = json_str.replace("'", "\"")
    return json_str


def update_stats(game_result):
    """
    更新玩家胡法统计数据
    参数:
    game_result (list): 单局游戏结果，每个子列表包含对应玩家的胡法编号。
    """
    for player_id, hand_types in enumerate(game_result):
        for hand in hand_types:
            player_stats[player_id][hand] += 1


def update_kinds(game_result):
    """
    更新玩家番型统计数据
    参数:
    game_result (list): 单局游戏结果，每个子列表包含对应番型的胡法编号
    """
    for player_id, hand_kinds in enumerate(game_result):
        for hand in hand_kinds:
            player_kinds[player_id][hand] += 1


def print_stats():
    """
    打印当前累计的胡法统计数据
    """
    for player_id, hand_stats in enumerate(player_stats):
        print(f"玩家 {player_id} 的胡法统计：")
        for hand_type, count in hand_stats.items():
            print(f"  胡法 {hand_type}: {count} 次", end=" ")
    print()
    for player_id, hand_kinds in enumerate(player_kinds):
        print(f"玩家 {player_id} 的番型统计：")
        for hand_type, count in hand_kinds.items():
            print(f"  番型 {hand_type}: {count} 次", end=" ")
    print()


@app.route("/get_nanchang", methods=["POST"])
def play():
    # try:
        data = request.get_json()
        print(">>>>>>>>>>> get_action >>>>>>>>")
        print(f"data: {data}")
        start_time = time.time()
        # app.logger.info('Received data: %s', data)
        action_type, card = recommend_service.get_action(data)
        end_time = time.time()
        print(f"action_type: {action_type}, card: {card}")
        # app.logger.info('Return data: %s%s', act, card)
        step_times.append(end_time - start_time)
        return jsonify({
            'action_type': action_type,
            'action_card': card
        })
    # except Exception as e:
    #     # print("[error]: get action failed")
    #     # app.logger.info('Received data: %s', data)
    #     return jsonify({"error": str(e)}), 400


@app.route("/ting_card", methods=["POST"])
def ting():
    data = request.get_json()
    try:
        # app.logger.info('Received data: %s', data)
        return jsonify({
            'error_no': 0,
            'error_msg': 'no error'
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/round_end", methods=["POST"])
def get_result():
    try:
        data = request.get_json()
        app.logger.info('Received data: %s', data)
        print(data)
        win_player_position = data.get('win_player_position', None)
        # 统计 win_player_position 出现的次数
        global cnt
        cnt += 1
        win_player_position_count[win_player_position] += 1
        # print(win_player_position_count)

        # app.logger.info('Received hu data: %s', data['hu_type'])
        total_point = data.get('total_score', None)
        for i in range(4):
            win_point[i] = win_point[i] + total_point[i]

        win_win_point[win_player_position] += total_point[win_player_position]

        update_stats(data['hu_type'])
        update_kinds(data['hu_right'])

        p50 = np.percentile(step_times, 50)
        p90 = np.percentile(step_times, 90)
        p99 = np.percentile(step_times, 99)
        p100 = np.percentile(step_times, 100)
        p_avg = sum(step_times) / len(step_times)

        if cnt % 100 == 0:
            app.logger.info(f"==================={cnt}======================")
            app.logger.info("场次：{}".format(cnt))
            app.logger.info("玩家胜场：{}".format(win_player_position_count))
            app.logger.info("玩家得分：{}".format(win_point))
            app.logger.info("玩家胜场得分：{}".format(win_win_point))
            app.logger.info(f"平均耗时={p_avg * 1e3:.2f} ms")
            app.logger.info(f"P50={p50 * 1e3:.2f} ms, P90={p90 * 1e3:.2f} ms, "f"P99={p99 * 1e3:.2f} ms, P100={p100 * 1e3:.2f} ms")
            print_stats()

        print("场次：{}".format(cnt))
        print("玩家胜场：{}".format(win_player_position_count))
        print("玩家胜场得分：{}".format(win_win_point))
        print("玩家得分：{}".format(win_point))

        return jsonify({
            'error_no': 0,
            'error_msg': 'no error'
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 400


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10011, debug=True)
