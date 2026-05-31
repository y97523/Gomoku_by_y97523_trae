#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
五子棋人机对战游戏 (Gomoku - Human vs AI)
==========================================

一个使用Python和Pygame库实现的五子棋游戏。
玩家执黑棋先手，与电脑AI进行对战。

游戏规则：
- 15x15标准棋盘
- 玩家执黑棋先下，电脑执白棋后下
- 先连成五子者获胜（横、竖、斜均可）
- 按R键或空格键可重新开始游戏

用trae应用ai编程的成果，大部分工作量由trae自动完成，
整个游戏只花了半天时间，就生成了可以玩的版本

作者：y97523
时间：2026年5月31日
依赖：pygame
"""

import pygame
import sys
import random

# =============================================================================
# Pygame 初始化
# =============================================================================

pygame.init()

# -----------------------------------------------------------------------------
# 游戏窗口常量
# -----------------------------------------------------------------------------
WIDTH = 640          # 窗口宽度（像素）
HEIGHT = 640          # 窗口高度（像素）
GRID_SIZE = 40        # 网格大小（每个格子的像素距离）
MARGIN = 40           # 棋盘边缘空白（像素）

# -----------------------------------------------------------------------------
# 颜色定义 (RGB元组)
# -----------------------------------------------------------------------------
WHITE = (255, 255, 255)       # 白色 - 电脑棋子
BLACK = (0, 0, 0)            # 黑色 - 玩家棋子
BROWN = (205, 133, 63)        # 棕色 - 棋盘木色

# -----------------------------------------------------------------------------
# 创建游戏窗口
# -----------------------------------------------------------------------------
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("五子棋 - 人机对战")

# =============================================================================
# 游戏状态变量
# =============================================================================

"""
棋盘表示：
- board[i][j] = 0 表示该位置为空
- board[i][j] = 1 表示该位置有玩家（黑棋）的棋子
- board[i][j] = 2 表示该位置有电脑（白棋）的棋子

坐标系统：
- i 表示横轴（从左到右，0-14）
- j 表示纵轴（从上到下，0-14）
- 棋盘左上角为(0,0)，右下角为(14,14)
"""
board = [[0 for _ in range(15)] for _ in range(15)]  # 15x15的棋盘
current_player = 1                                   # 当前回合（1=玩家，2=电脑）
game_over = False                                    # 游戏是否结束
winner = None                                        # 获胜者（1=玩家，2=电脑）

# -----------------------------------------------------------------------------
# 玩家常量定义
# -----------------------------------------------------------------------------
HUMAN = 1    # 玩家方（黑棋）
AI = 2       # 电脑方（白棋）

# =============================================================================
# 绘图函数
# =============================================================================

def draw_board():
    """
    绘制棋盘背景和网格线

    绘制内容：
    - 棋盘底色（木质棕色）
    - 15条横线和15条竖线（组成15x15的网格）
    - 5个星位标记（帮助玩家定位）
    """
    screen.fill(BROWN)

    # 绘制垂直网格线
    for i in range(15):
        pygame.draw.line(
            screen, BLACK,
            (MARGIN + i * GRID_SIZE, MARGIN),                           # 起点
            (MARGIN + i * GRID_SIZE, HEIGHT - MARGIN),                  # 终点
            1                                                             # 线宽
        )

    # 绘制水平网格线
    for i in range(15):
        pygame.draw.line(
            screen, BLACK,
            (MARGIN, MARGIN + i * GRID_SIZE),                           # 起点
            (WIDTH - MARGIN, MARGIN + i * GRID_SIZE),                   # 终点
            1                                                             # 线宽
        )

    # 绘制星位标记（天元和四个角星）
    # 星位位置：3-3、3-11、7-7、11-3、11-11
    for i in range(3, 12, 4):
        for j in range(3, 12, 4):
            pygame.draw.circle(
                screen, BLACK,
                (MARGIN + i * GRID_SIZE, MARGIN + j * GRID_SIZE),        # 圆心坐标
                4                                                          # 半径
            )


def draw_pieces():
    """
    绘制棋盘上所有的棋子

    遍历整个棋盘，对每个有棋子的位置绘制圆形棋子：
    - 黑棋（玩家）：黑色实心圆
    - 白棋（电脑）：白色实心圆 + 黑色边框
    """
    for i in range(15):
        for j in range(15):
            if board[i][j] != 0:  # 该位置有棋子
                # 根据棋子类型选择颜色
                color = BLACK if board[i][j] == HUMAN else WHITE

                # 计算棋子中心坐标
                center_x = MARGIN + i * GRID_SIZE
                center_y = MARGIN + j * GRID_SIZE

                # 绘制棋子（实心圆）
                pygame.draw.circle(screen, color, (center_x, center_y), 18)

                # 白棋需要额外绘制黑色边框，便于识别
                if board[i][j] == WHITE:
                    pygame.draw.circle(screen, BLACK, (center_x, center_y), 18, 1)


# =============================================================================
# 胜负判断
# =============================================================================

def check_win(x, y, player):
    """
    检查指定位置落子后是否形成五连

    参数：
        x     - 落子的横坐标（0-14）
        y     - 落子的纵坐标（0-14）
        player - 棋子类型（1=玩家，2=电脑）

    返回：
        True  - 已经形成五连，当前玩家获胜
        False - 未形成五连

    算法：
        从落子位置向四个方向（水平、垂直、正斜、反斜）检查，
        每个方向统计两端连续相同棋子的数量，
        如果总数>=5则获胜
    """
    # 四个方向的向量：(横坐标增量, 纵坐标增量)
    directions = [
        (1, 0),    # 水平向右
        (0, 1),    # 垂直向下
        (1, 1),    # 正斜方向（右上到左下）
        (1, -1)    # 反斜方向（左上到右下）
    ]

    for dx, dy in directions:
        count = 1  # 初始计数为1（包含当前落子）

        # 正向检查（从落子位置向正方向检查）
        for i in range(1, 5):
            nx, ny = x + dx * i, y + dy * i
            if 0 <= nx < 15 and 0 <= ny < 15 and board[nx][ny] == player:
                count += 1
            else:
                break

        # 反向检查（从落子位置向反方向检查）
        for i in range(1, 5):
            nx, ny = x - dx * i, y - dy * i
            if 0 <= nx < 15 and 0 <= ny < 15 and board[nx][ny] == player:
                count += 1
            else:
                break

        # 如果该方向连子数>=5，游戏结束
        if count >= 5:
            return True

    return False


# =============================================================================
# AI算法核心
# =============================================================================

def count_consecutive(x, y, dx, dy, player):
    """
    统计从指定位置沿某方向连续相同棋子的数量

    参数：
        x      - 起始横坐标
        y      - 起始纵坐标
        dx     - 横坐标增量（方向向量）
        dy     - 纵坐标增量（方向向量）
        player - 要统计的棋子类型（1或2）

    返回：
        count  - 连续相同棋子的数量（不包含起始位置）

    算法：
        从(x,y)位置开始，沿(dx,dy)方向前进，
        统计所有连续且等于player的棋子数量
    """
    count = 0
    while 0 <= x < 15 and 0 <= y < 15 and board[x][y] == player:
        count += 1
        x += dx
        y += dy
    return count


def evaluate_move(x, y, player):
    """
    评估在指定位置落子的价值分数

    参数：
        x      - 落子横坐标
        y      - 落子纵坐标
        player - 落子方（1=玩家，2=电脑）

    返回：
        score  - 该位置的评估分数（越高越好）
        -inf   - 如果位置已被占用

    评分规则：
        根据落子后形成的棋型进行评分：
        - 五连（必胜）：inf
        - 活四（两端空）：500000分
        - 冲四（一端堵）：100000分
        - 活三（两端空）：50000分
        - 冲三（一端堵）：10000分
        - 活二（两端空）：5000分
        - 冲二（一端堵）：500分
        - 中心位置加成：离中心越近分数越高
    """
    # 位置已被占用，返回负无穷
    if board[x][y] != 0:
        return -float('inf')

    score = 0
    directions = [(1, 0), (0, 1), (1, 1), (1, -1)]  # 四个方向

    # 评估四个方向
    for dx, dy in directions:
        # 统计该方向上的连续棋子数
        left_count = count_consecutive(x + dx, y + dy, dx, dy, player)
        right_count = count_consecutive(x - dx, y - dy, -dx, -dy, player)
        count = 1 + left_count + right_count  # 包含当前落子

        # 五连 - 必胜
        if count >= 5:
            return float('inf')

        # 统计该方向两端的空白位置数量
        empty_left = 0
        nx, ny = x - dx, y - dy
        while 0 <= nx < 15 and 0 <= ny < 15 and board[nx][ny] == 0:
            empty_left += 1
            nx -= dx
            ny -= dy

        empty_right = 0
        nx, ny = x + dx, y + dy
        while 0 <= nx < 15 and 0 <= ny < 15 and board[nx][ny] == 0:
            empty_right += 1
            nx += dx
            ny += dy

        total_empty = empty_left + empty_right

        # 根据棋型和端点情况给分
        if count == 4:
            # 四连 - 极高优先级
            if total_empty >= 2:
                score += 500000  # 活四（最强棋型）
            else:
                score += 100000  # 冲四

        elif count == 3:
            # 三连 - 高优先级
            if total_empty >= 2:
                score += 50000   # 活三
            else:
                score += 10000   # 冲三

        elif count == 2:
            # 二连 - 中等优先级
            if total_empty >= 2:
                score += 5000    # 活二
            else:
                score += 500     # 冲二

        elif count == 1:
            # 单子 - 低优先级
            if total_empty >= 2:
                score += 500     # 有发展潜力的位置
            else:
                score += 50      # 普通位置

    # 中心位置加成（棋盘中心为7,7）
    # 离中心越近，分数越高，鼓励占据中心
    dist = abs(x - 7) + abs(y - 7)
    score += (14 - dist) * 3

    return score


def find_threats(player):
    """
    找出所有能形成四连的威胁位置

    参数：
        player - 要检查的棋子类型（1或2）

    返回：
        threats - 所有四连威胁位置的列表

    用途：
        - 如果AI有四连威胁，立即落子获胜
        - 如果玩家有四连威胁，必须立即防守
        - 如果玩家有多个四连威胁，优先选择防守位置
    """
    threats = []

    # 遍历棋盘上所有空位
    for i in range(15):
        for j in range(15):
            if board[i][j] == 0:  # 空位
                # 检查四个方向
                for dx, dy in [(1, 0), (0, 1), (1, 1), (1, -1)]:
                    left_count = count_consecutive(i + dx, j + dy, dx, dy, player)
                    right_count = count_consecutive(i - dx, j - dy, -dx, -dy, player)

                    # 如果能形成四连（含当前落子）
                    if left_count + right_count + 1 >= 4:
                        threats.append((i, j))

    return threats


def ai_move():
    """
    AI决策函数 - 确定电脑下一步落子位置

    这是AI的核心算法，按照以下优先级进行决策：

    1. 【最高优先级】检查必胜机会
       └─ 如果AI已经有四连，直接落子获胜

    2. 【高优先级】检查防守需求
       ├─ 如果玩家有2个以上四连威胁 → 随机选择一个防守
       └─ 如果玩家有1个四连威胁 → 必须防守

    3. 【中等优先级】评估所有候选位置
       ├─ 收集周围2格内有棋子的空位作为候选
       ├─ 对每个位置评估：
       │   ├─ AI落子能得多少分（进攻能力）
       │   └─ 玩家在此落子能得多少分（防守价值）
       └─ 综合得分 = AI得分×1.2 + 玩家得分×1.5

    4. 【最低优先级】选择得分最高的位置
       └─ 如果有多个同分位置，随机选择

    返回：
        (x, y) - AI选择的落子位置
    """
    # 1. 检查必胜机会
    win_threats = find_threats(AI)
    if win_threats:
        return random.choice(win_threats)

    # 2. 检查防守需求
    block_threats = find_threats(HUMAN)
    if len(block_threats) >= 2:
        # 玩家有多个威胁，随机选择一个防守
        return random.choice(block_threats)
    elif block_threats:
        # 玩家有一个威胁，必须防守
        return block_threats[0]

    # 3. 评估所有候选位置
    best_score = -float('inf')
    best_moves = []

    # 收集候选位置（周围2格内有棋子的空位）
    candidates = []
    for i in range(15):
        for j in range(15):
            if board[i][j] == 0:  # 空位
                has_neighbor = False
                # 检查周围2格范围
                for dx in [-2, -1, 0, 1, 2]:
                    for dy in [-2, -1, 0, 1, 2]:
                        nx, ny = i + dx, j + dy
                        if 0 <= nx < 15 and 0 <= ny < 15 and board[nx][ny] != 0:
                            has_neighbor = True
                            break
                    if has_neighbor:
                        break

                # 候选条件：周围有棋子，或者是中心位置
                if has_neighbor or (i == 7 and j == 7):
                    candidates.append((i, j))

    # 如果没有候选位置（开局），选择中心点
    if not candidates:
        return (7, 7)

    # 评估每个候选位置
    for x, y in candidates:
        # 评估AI落子的得分（进攻价值）
        ai_score = evaluate_move(x, y, AI)
        # 评估玩家落子的得分（防守价值）
        human_score = evaluate_move(x, y, HUMAN)

        # 综合得分 = AI得分×1.2（进攻权重）+ 玩家得分×1.5（防守权重）
        # 防守权重更高，因为好的防守能阻止对手进攻
        score = ai_score * 1.2 + human_score * 1.5

        # 更新最佳位置
        if score > best_score:
            best_score = score
            best_moves = [(x, y)]
        elif score == best_score:
            best_moves.append((x, y))

    # 4. 从得分最高的位置中随机选择一个
    return random.choice(best_moves)


# =============================================================================
# 界面绘制
# =============================================================================

def draw_status():
    """
    绘制游戏状态信息

    显示内容：
    - 当前回合状态（你的回合/电脑思考中）
    - 游戏结束时的获胜信息
    - 重新开始提示

    字体：
        优先使用Windows系统中的中文字体（微软雅黑、黑体、宋体等）
        如果都不可用，使用默认字体
    """
    # 字体路径列表（按优先级排序）
    font_paths = [
        r"C:\Windows\Fonts\msyh.ttc",      # 微软雅黑
        r"C:\Windows\Fonts\simhei.ttf",     # 黑体
        r"C:\Windows\Fonts\simsun.ttc",     # 宋体
        r"C:\Windows\Fonts\msyhbd.ttc",    # 微软雅黑粗体
        r"C:\Windows\Fonts\simkai.ttf",     # 楷体
        r"C:\Windows\Fonts\mingliu.ttc",    # 明体
    ]

    font = None
    # 尝试加载中文字体
    for path in font_paths:
        try:
            font = pygame.font.Font(path, 24)
            break
        except Exception as e:
            continue

    # 如果都加载失败，使用系统默认字体
    if font is None:
        try:
            font = pygame.font.SysFont('Microsoft YaHei', 24)
        except:
            font = pygame.font.Font(None, 24)

    # 根据游戏状态生成显示文本
    if game_over:
        if winner == HUMAN:
            text_str = "恭喜你获胜！按R重新开始"
        else:
            text_str = "电脑获胜！按R重新开始"
    else:
        if current_player == HUMAN:
            text_str = "你的回合 (黑棋)"
        else:
            text_str = "电脑思考中..."

    # 渲染文本
    text = font.render(text_str, True, BLACK)

    # 获取文本矩形（用于居中和绘制背景）
    text_rect = text.get_rect(center=(WIDTH // 2, HEIGHT - 25))

    # 绘制文本背景框
    pygame.draw.rect(
        screen, (222, 184, 135),  # 浅棕色背景
        (text_rect.left - 10, text_rect.top - 5,
         text_rect.width + 20, text_rect.height + 10),
        border_radius=5  # 圆角矩形
    )

    # 绘制文本
    screen.blit(text, text_rect)


# =============================================================================
# 游戏控制
# =============================================================================

def reset_game():
    """
    重置游戏到初始状态

    重置内容：
    - 清空棋盘（所有位置设为0）
    - 设置玩家先手（黑棋）
    - 游戏状态设为未结束
    - 获胜者设为None

    可通过按R键或空格键调用
    """
    global board, current_player, game_over, winner
    board = [[0 for _ in range(15)] for _ in range(15)]
    current_player = HUMAN
    game_over = False
    winner = None


# =============================================================================
# 游戏主循环
# =============================================================================

"""
游戏主循环流程：

1. 处理输入事件
   ├─ 按R键或空格键 → 重新开始游戏
   └─ 点击关闭按钮 → 退出游戏

2. 处理玩家落子
   ├─ 检测鼠标点击
   ├─ 转换为棋盘坐标
   ├─ 检查位置是否有效
   ├─ 落子并检查是否获胜
   └─ 切换到电脑回合

3. 处理AI落子
   ├─ 调用ai_move()决策
   ├─ 电脑落子（延迟0.5秒模拟思考）
   └─ 检查是否获胜

4. 绘制画面
   ├─ 绘制棋盘
   ├─ 绘制棋子
   └─ 绘制状态信息

5. 刷新屏幕
   └─ 控制帧率为30FPS
"""

# 创建时钟对象（用于控制帧率）
clock = pygame.time.Clock()
ai_turn = False  # 标记是否为AI回合

# 游戏主循环
while True:
    # 检测按键（用于重新开始）
    keys = pygame.key.get_pressed()
    if keys[pygame.K_r] or keys[pygame.K_SPACE]:
        reset_game()

    # 处理事件
    for event in pygame.event.get():
        # 退出事件
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        # 鼠标点击事件（玩家落子）
        if event.type == pygame.MOUSEBUTTONDOWN and not game_over and current_player == HUMAN:
            x, y = event.pos

            # 将像素坐标转换为棋盘坐标
            grid_x = round((x - MARGIN) / GRID_SIZE)
            grid_y = round((y - MARGIN) / GRID_SIZE)

            # 检查位置是否有效（棋盘范围内且为空）
            if (0 <= grid_x < 15 and 0 <= grid_y < 15 and
                board[grid_x][grid_y] == 0):

                # 玩家落子
                board[grid_x][grid_y] = HUMAN

                # 检查是否获胜
                if check_win(grid_x, grid_y, HUMAN):
                    game_over = True
                    winner = HUMAN
                else:
                    # 切换到电脑回合
                    current_player = AI
                    ai_turn = True

    # AI回合处理
    if ai_turn and not game_over:
        # 刷新屏幕（让玩家看到游戏状态）
        pygame.display.flip()

        # 延迟0.5秒（模拟AI思考）
        pygame.time.delay(500)

        # AI决策落子
        x, y = ai_move()
        board[x][y] = AI

        # 检查是否获胜
        if check_win(x, y, AI):
            game_over = True
            winner = AI
        else:
            # 切换回玩家回合
            current_player = HUMAN

        ai_turn = False

    # 绘制游戏画面
    draw_board()      # 绘制棋盘
    draw_pieces()     # 绘制棋子
    draw_status()     # 绘制状态信息

    # 刷新屏幕
    pygame.display.flip()

    # 控制帧率为30FPS
    clock.tick(30)


# =============================================================================
# 程序结束
# =============================================================================

"""
使用说明：
1. 运行此脚本启动游戏
2. 使用鼠标点击棋盘落子（你是黑棋，先手）
3. 电脑会自动回应（白棋）
4. 先连成五子者获胜
5. 按R键或空格键可随时重新开始
6. 点击窗口关闭按钮退出游戏

游戏技巧：
- 尝试形成活三、活四等强棋型
- 注意防守电脑的威胁
- 占据中心位置通常更有优势
- 斜线方向也经常是致胜关键
"""
