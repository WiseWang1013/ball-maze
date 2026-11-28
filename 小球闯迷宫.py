#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小球闯迷宫 · 逃脱圆圈迷宫 —— Python (tkinter) 版

原版：王智涵 的 小码王 Scratch3 作品《小球闯迷宫 4.1》
玩法：小球困在几层旋转圆环里，等缺口转过来钻出去；全部钻出后跑到左上角终点。
      碰到圆环就死。

运行： 双击本文件（或「运行游戏.bat」），或 `python 小球闯迷宫.py`
自检： `python 小球闯迷宫.py --test`   （不开窗口，只跑逻辑断言 + 机器人）

只用标准库：tkinter / winsound(可选) / json / os / random / math。
"""

import json
import math
import os
import random
import sys
import time

# ------------------------------------------------------------------ 常量
W, H = 480.0, 360.0                  # 逻辑舞台（与原版 Scratch 一致）
RING_CX, RING_CY = 0.0, 9.0          # 圆环中心（世界坐标，y 向上）
GOAL_X, GOAL_Y, GOAL_BOX = -195.0, 129.0, 20.0
BALL_R = 5.0
BALL_SPEED = 200.0
RING_BAND = 9.0                      # 球心离环 <=9px 算碰到 / 算没脱出
RING_MIN_R, RING_MAX_R = 26.0, 162.0
TURN_DEG = 7.0                       # 原版：每次转 7°
TICK_K = 0.35                        # 「等待 速 秒」压缩成 0.35×速
RING_COLORS = [(255, 43, 214), (56, 232, 255), (166, 124, 255),
               (255, 212, 94), (77, 255, 158)]
BG_RGB = (6, 4, 18)

MODES = {
    'easy':    dict(name='简单', levels=6,  lives=9, rings=4),
    'hard':    dict(name='困难', levels=32, lives=1, rings=5),
    'extreme': dict(name='极限', levels=1,  lives=1, rings=5),
    'custom':  dict(name='自定义', levels=3, lives=1, rings=4),
}

HERE = os.path.dirname(os.path.abspath(__file__))
CFG_PATH = os.path.join(HERE, 'config.json')
SCORE_PATH = os.path.join(HERE, 'scores.json')


# ------------------------------------------------------------------ 工具
def clamp(v, a, b):
    return a if v < a else (b if v > b else v)


def ang_diff(a, b):
    """a-b 归一化到 [-180,180)"""
    d = (a - b) % 360.0
    if d >= 180.0:
        d -= 360.0
    return d


def hx(rgb, mul=1.0):
    r, g, b = (int(clamp(c * mul, 0, 255)) for c in rgb)
    return '#%02x%02x%02x' % (r, g, b)


def mix(rgb, other, t):
    """两色按 t 混合（tkinter 没有 alpha，用混色模拟变暗/淡出）"""
    return tuple(rgb[i] * (1 - t) + other[i] * t for i in range(3))


def fmt_time(t):
    m = int(t // 60)
    return '%02d:%04.1f' % (m, t - m * 60)


def fmt_time_long(t):
    m = int(t // 60)
    return '%02d:%06.3f' % (m, t - m * 60)


def load_json(path, default):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    except Exception:
        pass


# ------------------------------------------------------------------ 逻辑层
class World:
    """纯逻辑，不依赖 tkinter，--test 里直接跑断言"""

    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.mode = 'easy'
        self.custom = dict(rings=4, levels=3, speed=1.0)
        self.level = 0
        self.levels = 6
        self.lives = 9
        self.speed0 = 1.0
        self.speed = 1.0
        self.time = 0.0
        self.playing = False
        self.rings = []
        self.ball = [RING_CX, RING_CY]
        self.trail = []
        self.particles = []
        self.invuln = 0.0
        self.dead_t = 0.0
        self.death_pending = False
        self.clear_t = 0.0
        self.escaped_n = 0
        self.escaped = False
        self.escaped_t = 0.0
        self.over = None
        self.events = []
        self.bot_input = None
        self.last_hit = None
        self.toast_msg = ''
        self.toast_t = 0.0

    # -- 圆环 ----------------------------------------------------
    def ring_count(self):
        if self.mode == 'custom':
            return int(self.custom['rings'])
        return int(MODES[self.mode]['rings'])

    def make_ring_defs(self, n, level):
        min_r = RING_MIN_R if n >= 5 else (42.0 if n == 4 else 58.0)
        step = 0.0 if n <= 1 else (RING_MAX_R - min_r) / (n - 1)
        defs = []
        for i in range(n):
            r = int(round(min_r + step * i))
            out = n - 1 - i                      # 0 = 最外圈
            gap = clamp(int(round(74 + (RING_MAX_R - r) * 0.16 - level * 1.5)), 52, 94)
            defs.append(dict(R=r, gap=gap,
                             dir=1 if out % 2 == 0 else -1,
                             color=RING_COLORS[out % len(RING_COLORS)],
                             base=1 + (i % 3) * 0.12))
        return defs

    def new_rings(self):
        n = self.ring_count()
        defs = self.make_ring_defs(n, self.level)
        self.rings = []
        for i, d in enumerate(defs):
            if self.mode == 'extreme':
                out = n - 1 - i
                tick = 0.34 + out * 0.05
            else:
                tick = self.speed * d['base']
            tick = clamp(tick * TICK_K, 0.09, 1.8)
            self.rings.append(dict(R=d['R'], gap=d['gap'], dir=d['dir'],
                                   color=d['color'], omega=TURN_DEG / tick,
                                   gap_a=self.rng.uniform(0, 360),
                                   flash=0.0, prev_d=None, out=False))
        self.escaped_n = 0
        self.escaped = False
        self.escaped_t = 0.0

    def reset_ball(self):
        self.ball[0] = RING_CX
        self.ball[1] = RING_CY
        self.trail = []
        self.invuln = 0.9

    # -- 流程 ----------------------------------------------------
    def start(self, mode):
        m = MODES[mode]
        self.mode = mode
        self.levels = int(self.custom['levels']) if mode == 'custom' else int(m['levels'])
        self.level = 0
        self.lives = int(m['lives'])
        self.speed0 = float(self.custom['speed']) if mode == 'custom' else 1.0
        self.speed = self.speed0
        self.time = 0.0
        self.dead_t = 0.0
        self.clear_t = 0.0
        self.death_pending = False
        self.invuln = 0.0
        self.over = None
        self.particles = []
        self.toast_t = 0.0
        self.playing = True
        self.new_rings()
        self.reset_ball()

    def restart_level(self):
        self.dead_t = 0.0
        self.death_pending = False
        self.clear_t = 0.0
        self.invuln = 0.0
        self.speed = self.speed0
        self.new_rings()
        self.reset_ball()

    def toast(self, msg, t=1.6):
        self.toast_msg = msg
        self.toast_t = t

    def die(self):
        self.dead_t = 0.65
        self.death_pending = True
        self.invuln = 1.0
        self.burst(self.ball[0], self.ball[1], 22, (255, 79, 168))
        self.events.append('die')
        self.lives -= 1

    def level_clear(self):
        self.level += 1
        self.burst(GOAL_X, GOAL_Y, 28, (255, 212, 94))
        if self.level >= self.levels:
            self.end_game(True)
            return
        self.clear_t = 1.4
        self.events.append('level')
        self.speed = max(0.2, self.speed - 0.1)
        self.new_rings()
        self.reset_ball()
        self.toast('第 %d 关 · 圆环加速' % (self.level + 1))

    def end_game(self, win):
        self.playing = False
        self.over = 'win' if win else 'fail'
        self.events.append('win' if win else 'fail')

    def burst(self, x, y, n, color):
        for _ in range(n):
            a = self.rng.uniform(0, math.tau)
            sp = self.rng.uniform(40, 190)
            self.particles.append(dict(x=x, y=y, vx=math.cos(a) * sp, vy=math.sin(a) * sp,
                                       life=self.rng.uniform(.35, .8), max=.8,
                                       color=color, r=self.rng.uniform(1.0, 2.6)))

    # -- 每帧 ----------------------------------------------------
    def update(self, dt, keys=(), pointer=None):
        self.toast_t = max(0.0, self.toast_t - dt)
        self.clear_t = max(0.0, self.clear_t - dt)
        for p in self.particles:
            p['x'] += p['vx'] * dt
            p['y'] += p['vy'] * dt
            p['life'] -= dt
            p['vx'] *= .98
            p['vy'] *= .98
        self.particles = [p for p in self.particles if p['life'] > 0]
        if not self.playing:
            return

        self.time += dt
        self.dead_t = max(0.0, self.dead_t - dt)
        self.invuln = max(0.0, self.invuln - dt)
        if self.escaped_t > 0:
            self.escaped_t = max(0.0, self.escaped_t - dt)

        if self.death_pending and self.dead_t <= 0:
            self.death_pending = False
            if self.lives <= 0:
                self.end_game(False)
                return
            self.reset_ball()
            self.toast('命 -1 · 回到中心')

        for r in self.rings:
            r['gap_a'] = (r['gap_a'] + r['dir'] * r['omega'] * dt + 360.0) % 360.0
            r['flash'] = max(0.0, r['flash'] - dt * 2.2)

        # 输入
        ix = iy = 0.0
        spd = BALL_SPEED
        if 'left' in keys:
            ix -= 1
        if 'right' in keys:
            ix += 1
        if 'up' in keys:
            iy += 1
        if 'down' in keys:
            iy -= 1
        if pointer:
            px, py = pointer
            ln = math.hypot(px, py)
            if ln > 1e-6:
                ix, iy = px / ln, py / ln
                spd = BALL_SPEED * clamp(ln / 70.0, 0.3, 1.0)
        if 'shift' in keys:
            spd *= 0.35
        if self.bot_input:
            ix, iy, sc = self.bot_input
            spd = BALL_SPEED * sc
        if self.dead_t > 0:
            ix = iy = 0.0

        n = math.hypot(ix, iy)
        if n > 0:
            ix /= n
            iy /= n
            self.ball[0] = clamp(self.ball[0] + ix * spd * dt, -W / 2 + 6, W / 2 - 6)
            self.ball[1] = clamp(self.ball[1] + iy * spd * dt, -H / 2 + 6, H / 2 - 6)

        self.trail.insert(0, (self.ball[0], self.ball[1]))
        del self.trail[14:]

        rd = math.hypot(self.ball[0] - RING_CX, self.ball[1] - RING_CY)
        for r in self.rings:
            if r['prev_d'] is not None:
                a = r['prev_d'] - r['R']
                b = rd - r['R']
                if a * b < 0:
                    r['flash'] = 1.0
                    self.events.append('pass')
            r['prev_d'] = rd

        # ===== 自动判断脱出了几层环 =====
        n_out = 0
        for r in self.rings:
            r['out'] = rd > r['R'] + RING_BAND
            if r['out']:
                n_out += 1
        self.escaped_n = n_out
        all_out = bool(self.rings) and n_out == len(self.rings)
        if all_out and not self.escaped:
            self.escaped = True
            self.escaped_t = 1.8
            self.events.append('escape')
            self.toast('全部圆环已脱出 · 冲向终点！')
        elif not all_out:
            self.escaped = False

        if self.dead_t > 0:
            return

        if self.invuln <= 0:
            for r in self.rings:
                if self.hits_ring(r, rd):
                    ang = math.degrees(math.atan2(self.ball[1] - RING_CY,
                                                  self.ball[0] - RING_CX))
                    self.last_hit = dict(R=r['R'], d=round(rd, 1),
                                         diff=round(ang_diff(ang, r['gap_a']), 1),
                                         gap=r['gap'])
                    self.die()
                    return

        near = (abs(self.ball[0] - GOAL_X) < GOAL_BOX and
                abs(self.ball[1] - GOAL_Y) < GOAL_BOX)
        if near and self.escaped:
            self.level_clear()

    def hits_ring(self, r, rd):
        if abs(rd - r['R']) > RING_BAND:
            return False
        ang = math.degrees(math.atan2(self.ball[1] - RING_CY, self.ball[0] - RING_CX))
        tol = math.degrees(math.asin(clamp((BALL_R + 4.0) / max(1.0, r['R']), 0, 1)))
        return abs(ang_diff(ang, r['gap_a'])) > (r['gap'] / 2 - tol)


# ------------------------------------------------------------------ 机器人（自检用）
def run_bot(world, mode, max_t=60.0, dt=1 / 60.0, trace=None):
    world.start(mode)
    world.last_hit = None
    t = 0.0
    li = 0
    phase = 'seek'
    last_level = -1
    while t < max_t and world.playing and world.over is None:
        if world.level != last_level:
            last_level = world.level
            li = 0
            phase = 'seek'
        n = len(world.rings)
        bx, by = world.ball
        if math.hypot(bx - RING_CX, by - RING_CY) < 12:
            # 掉命后回到中心：重新从第一层钻起，否则机器人会以为已经全部脱出
            li = 0
            phase = 'seek'
        if li >= n:
            # 出环后先沿外圈绕到「终点方向」，再直线过去（否则斜着切回来会撞环）
            ga = math.degrees(math.atan2(GOAL_Y - RING_CY, GOAL_X - RING_CX))
            ba = math.degrees(math.atan2(by - RING_CY, bx - RING_CX))
            dd = math.hypot(bx - RING_CX, by - RING_CY)
            diff = ang_diff(ga, ba)
            if dd < 205 or abs(diff) > 8:
                a2 = math.radians(ba + clamp(diff, -24, 24))
                tx = RING_CX + math.cos(a2) * 205
                ty = RING_CY + math.sin(a2) * 205
            else:
                tx, ty = GOAL_X, GOAL_Y
        else:
            r = world.rings[li]
            dx, dy = bx - RING_CX, by - RING_CY
            d = math.hypot(dx, dy)
            ang = math.degrees(math.atan2(dy, dx))
            diff = ang_diff(r['gap_a'], ang)
            inner_edge = (world.rings[li - 1]['R'] + 11) if li > 0 else 0.0
            rw = max(10.0, (inner_edge + (r['R'] - 12)) / 2.0)
            travel = max(0.0, r['R'] + 13 - d) / BALL_SPEED
            gap_then = r['gap_a'] + r['dir'] * r['omega'] * travel
            if phase == 'seek':
                if abs(d - rw) > 5:
                    tx = RING_CX + math.cos(math.radians(ang)) * rw
                    ty = RING_CY + math.sin(math.radians(ang)) * rw
                else:
                    arc_t = abs(diff) * math.pi / 180 * rw / (BALL_SPEED * 0.7)
                    aim = r['gap_a'] + r['dir'] * r['omega'] * arc_t
                    step = math.radians(ang + clamp(ang_diff(aim, ang), -24, 24))
                    tx = RING_CX + math.cos(step) * rw
                    ty = RING_CY + math.sin(step) * rw
                tol = math.degrees(math.asin(clamp((BALL_R + 4) / r['R'], 0, 1)))
                if abs(d - rw) < 6 and abs(ang_diff(gap_then, ang)) < r['gap'] / 2 - tol - 10:
                    phase = 'dash'
            else:
                step = math.radians(ang)
                tx = RING_CX + math.cos(step) * (r['R'] + 13)
                ty = RING_CY + math.sin(step) * (r['R'] + 13)
                if d > r['R'] + 10:
                    li += 1
                    phase = 'seek'
        vx, vy = tx - bx, ty - by
        L = math.hypot(vx, vy) or 1.0
        dd_now = math.hypot(bx - RING_CX, by - RING_CY)
        world.bot_input = (vx / L, vy / L,
                           1.0 if phase == 'dash' else (0.35 if dd_now < 45 else 0.7))
        if trace is not None:
            trace.append((round(t, 2), li, phase, round(dd_now, 1)))
        world.update(dt, ())
        world.events.clear()
        t += dt
    world.bot_input = None
    return dict(level=world.level, t=t, over=world.over, hit=world.last_hit)


# ------------------------------------------------------------------ 自检
def selftest():
    out = []

    def ok(name, cond):
        out.append(('PASS ' if cond else 'FAIL ') + name)

    w = World(seed=1)
    ring = dict(R=100, gap=60, gap_a=30.0)

    def place(deg, R):
        w.ball[0] = RING_CX + R * math.cos(math.radians(deg))
        w.ball[1] = RING_CY + R * math.sin(math.radians(deg))

    place(30, 100)
    ok('缺口正中不撞', not w.hits_ring(ring, 100))
    place(85, 100)
    ok('缺口一侧算撞', w.hits_ring(ring, 100))
    place(-25, 100)
    ok('缺口另一侧算撞', w.hits_ring(ring, 100))
    place(120, 60)
    ok('环内侧不撞', not w.hits_ring(ring, 60))
    place(120, 140)
    ok('环外侧不撞', not w.hits_ring(ring, 140))

    ok('时间格式 短', fmt_time(61.2) == '01:01.2')
    ok('时间格式 长', fmt_time_long(61.234) == '01:01.234')
    ok('模式数值', MODES['easy']['levels'] == 6 and MODES['easy']['lives'] == 9 and
       MODES['hard']['levels'] == 32 and MODES['extreme']['levels'] == 1)
    ok('圈数 简单4 / 困难5 / 极限5',
       MODES['easy']['rings'] == 4 and MODES['hard']['rings'] == 5 and MODES['extreme']['rings'] == 5)

    for n, first, last in ((3, 58, 162), (4, 42, 162), (5, 26, 162)):
        defs = w.make_ring_defs(n, 0)
        ok('半径排布 %d 圈 (%d..%d)' % (n, defs[0]['R'], defs[-1]['R']),
           len(defs) == n and defs[0]['R'] == first and defs[-1]['R'] == last)

    # 连过 6 关 → 胜利
    w.start('easy')
    for _ in range(6):
        w.invuln = 0
        w.ball = [GOAL_X, GOAL_Y]
        w.update(1 / 60)
    ok('连过 6 关 level=6', w.level == 6)
    ok('六关后判胜', w.over == 'win')

    # 撞环掉命
    w.start('easy')
    r0 = w.rings[0]
    w.invuln = 0
    place(r0['gap_a'] + 180, r0['R'])
    w.update(1 / 60)
    ok('撞圆环掉 1 命', w.lives == 8)
    for _ in range(45):
        w.update(1 / 60)
    ok('死后回到中心', math.hypot(w.ball[0] - RING_CX, w.ball[1] - RING_CY) < 1 and w.lives == 8)

    # 极限五环由内到外越来越快
    w.start('extreme')
    om = [r['omega'] for r in w.rings]
    ok('极限五环由内到外越来越快', len(om) == 5 and all(om[i] < om[i + 1] for i in range(4)))

    # 每过一关速度 -0.1
    w.start('custom')
    sp0 = w.speed
    w.invuln = 0
    w.ball = [GOAL_X, GOAL_Y]
    w.update(1 / 60)
    ok('过关后速度 -0.1', abs(w.speed - (sp0 - 0.1)) < 1e-9)

    # 脱出计数
    w.start('easy')
    ok('出生在中心 → 圆环 0/4', w.escaped_n == 0 and not w.escaped)
    w.invuln = 0
    w.ball = [RING_CX, RING_CY + 100]
    w.update(1 / 60)
    ok('钻出 2 层 → 圆环 2/4', w.escaped_n == 2 and not w.escaped)
    w.ball = [RING_CX, RING_CY + 180]
    w.update(1 / 60)
    ok('钻出全部 → 4/4 且 escaped', w.escaped_n == 4 and w.escaped)
    w.ball = [RING_CX, RING_CY + 22]
    w.update(1 / 60)
    ok('缩回去 → 计数回落', w.escaped_n == 0 and not w.escaped)

    # 终点框 ±20
    w.start('easy')
    w.invuln = 0
    w.ball = [GOAL_X + 19, GOAL_Y + 19]
    w.update(1 / 60)
    ok('终点框内过关', w.level == 1)
    w.start('easy')
    w.invuln = 0
    w.ball = [GOAL_X + 21, GOAL_Y + 21]
    w.update(1 / 60)
    ok('终点框外不过关', w.level == 0)

    w.start('easy')
    for i in range(180):
        w.update(1 / 60, ('up',) if i < 90 else ('right',))
        w.events.clear()
    ok('连跑 3 秒无异常', True)

    best_e = max(run_bot(World(seed=k), 'easy', 60)['level'] for k in (1, 2, 3, 4))
    ok('机器人 · 简单模式 4 局最好 %d 关' % best_e, best_e >= 4)
    best_h = max(run_bot(World(seed=k), 'hard', 60)['level'] for k in (1, 2, 3, 4))
    ok('机器人 · 困难模式 4 局最好 %d 关' % best_h, best_h >= 2)

    print('\n'.join(out))
    total = len(out)
    fails = sum(1 for s in out if s.startswith('FAIL'))
    print('\n%d 项，%d 通过，%d 失败' % (total, total - fails, fails))
    return 0 if fails == 0 else 1


# ------------------------------------------------------------------ 界面层
def main():
    import tkinter as tk

    # 高分屏下让 1 逻辑像素 = 1 物理像素，否则窗口会被系统放大 1.5 倍跑出屏幕
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

    cfg = load_json(CFG_PATH, {})
    custom = dict(rings=int(cfg.get('cus_rings', 4)),
                  levels=int(cfg.get('cus_levels', 3)),
                  speed=float(cfg.get('cus_speed', 1.0)))
    mute = bool(cfg.get('mute', False))

    root = tk.Tk()
    root.title('小球闯迷宫 · 逃脱圆圈迷宫（Python 版）')
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    S = round(clamp((sh - 110) / H, 1.1, 2.0) * 10) / 10.0
    cw, ch = int(W * S), int(H * S)
    root.geometry('%dx%d' % (cw, ch))
    root.resizable(False, False)
    root.configure(bg=hx(BG_RGB))

    cv = tk.Canvas(root, width=cw, height=ch, bg=hx(BG_RGB), highlightthickness=0)
    cv.pack(fill='both', expand=True)
    cv.focus_set()

    world = World()
    world.custom = custom

    st = dict(ui='title', buttons=[], keys=set(), drag=None, skin=int(cfg.get('skin', 0)))
    fonts = {}

    def F(px, bold=False):
        key = (px, bold)
        if key not in fonts:
            fonts[key] = ('Microsoft YaHei', -max(8, int(px * S)), 'bold' if bold else 'normal')
        return fonts[key]

    def P(x, y):
        return (W / 2 + x) * S, (H / 2 - y) * S

    def PS(v):
        return v * S

    # ---- 音效（winsound；没有就静音） ----
    try:
        import queue
        import threading
        import winsound

        q = queue.Queue()

        def _player():
            while True:
                seq = q.get()
                if seq is None:
                    return
                if mute:
                    continue
                for f, d in seq:
                    try:
                        winsound.Beep(int(f), int(d))
                    except Exception:
                        pass

        threading.Thread(target=_player, daemon=True).start()

        SEQ = dict(
            pass_=[(880, 40)],
            escape=[(784, 50), (988, 50), (1319, 60)],
            die=[(220, 90), (120, 120)],
            level=[(523, 60), (659, 60), (784, 60), (1046, 70)],
            win=[(523, 70), (659, 70), (784, 70), (1046, 90)],
            fail=[(392, 90), (330, 90), (262, 120)],
            click=[(660, 25)],
        )

        def play(name):
            if not mute and name in SEQ:
                q.put(SEQ[name])
    except Exception:
        def play(name):
            pass

    # ---- 背景星空（只画一次） ----
    rnd = random.Random(7)
    for _ in range(140):
        x, y = rnd.uniform(0, cw), rnd.uniform(0, ch)
        r = rnd.uniform(0.6, 1.7) * S / 2
        cv.create_oval(x - r, y - r, x + r, y + r, fill='#ffffff' if rnd.random() < .75 else '#bfe6ff',
                       outline='', tags='bg')

    # ---- UI 小工具 ----
    def clear_ui():
        cv.delete('ui')
        st['buttons'] = []

    def label(x, y, text, size=14, color='#dfe8ff', bold=False, anchor='center'):
        cv.create_text(x, y, text=text, fill=color, font=F(size, bold), anchor=anchor, tags='ui')

    def new_button(cx, cy, w_, h_, text, cb, primary=False, fs=14):
        x0, y0, x1, y1 = cx - w_ / 2, cy - h_ / 2, cx + w_ / 2, cy + h_ / 2
        cv.create_rectangle(x0, y0, x1, y1, fill='#ff3fd0' if primary else '#232048',
                            outline='#8d8ce0', width=max(1, int(S)), tags='ui')
        cv.create_text(cx, cy, text=text, fill='#ffffff', font=F(fs, True), tags='ui')
        st['buttons'].append((x0, y0, x1, y1, cb))

    # ---- 界面 ----
    def ui_title():
        clear_ui()
        st['ui'] = 'title'
        cx = cw / 2
        label(cx, ch * .22, 'S C R A T C H   ·   R E M A K E', 10, '#8fb6ff')
        label(cx, ch * .33, '小球闯迷宫', 25, '#ffffff', True)
        label(cx, ch * .42, '逃脱圆圈迷宫 · 正式版　Python 重制', 11, '#8fa3c8')
        new_button(cx, ch * .56, PS(150), PS(42), '开始游戏', ui_mode, True, 16)
        by = ch * .70
        new_button(cx - PS(120), by, PS(105), PS(34), '游戏说明', ui_howto, False, 12)
        new_button(cx, by, PS(105), PS(34), '皮肤', ui_skins, False, 12)
        new_button(cx + PS(120), by, PS(105), PS(34), '排行榜', ui_scores, False, 12)
        label(cx, ch * .84, '原版：小码王 Scratch3 作品《小球闯迷宫 4.1》', 9, '#6e7fa3')

    def ui_howto():
        clear_ui()
        st['ui'] = 'howto'
        cx = cw / 2
        label(cx, ch * .11, '怎么玩', 20, '#ffffff', True)
        lines = [
            '· 小球出生在迷宫中心的旋转圆环里（简单 4 圈、困难/极限 5 圈、自定义 3~5 圈）。',
            '· 方向键 / WASD 八方向移动；按住 Shift 慢走微调。',
            '· 每层环有一个缺口，等缺口转过来钻出去；碰到圆环就死。',
            '· 左下角「圆环 2/5」自动统计脱出了几层，已脱出的环会变暗。',
            '· 全部脱出后终点变绿，跑到左上角终点即过关；每过一关圆环更快。',
            '· ESC 暂停，R 重开本关，M 静音；按 8 直接通关（原版彩蛋）。',
        ]
        y = ch * .24
        for s in lines:
            label(cx - PS(200), y, s, 11, '#cfdcff', False, 'w')
            y += PS(30)
        new_button(cx, ch * .86, PS(120), PS(34), '返回', ui_title, True, 12)

    def ui_mode():
        clear_ui()
        st['ui'] = 'mode'
        cx = cw / 2
        label(cx, ch * .11, '选择模式', 20, '#ffffff', True)
        label(cx, ch * .18, '（点卡片开始）', 10, '#8fa3c8')
        cards = [('easy', '简单', '6 关 9 命 · 4 圈'), ('hard', '困难', '32 关 1 命 · 5 圈'),
                 ('extreme', '极限', '1 关极速 · 5 圈'), ('custom', '自定义', '圈数/关卡/初速')]
        bw, bh = PS(96), PS(92)
        y = ch * .40
        for i, (key, name, desc) in enumerate(cards):
            x = cx + (i - 1.5) * (bw + PS(12))
            cv.create_rectangle(x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2,
                                fill='#1b1a3e', outline='#5a5aa8', width=max(1, int(S)), tags='ui')
            label(x, y - bh * .18, name, 14, '#ffffff', True)
            label(x, y + bh * .16, desc, 8, '#8fa3c8')
            st['buttons'].append((x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2,
                                  lambda k=key: (ui_custom() if k == 'custom' else start(k))))
        new_button(cx, ch * .86, PS(110), PS(32), '返回', ui_title, False, 11)

    def ui_custom():
        clear_ui()
        st['ui'] = 'custom'
        cx = cw / 2
        label(cx, ch * .11, '自定义', 20, '#ffffff', True)
        rows = [('圈数', 'rings', 3, 5, 1, lambda v: '%d' % int(v)),
                ('关卡', 'levels', 1, 12, 1, lambda v: '%d' % int(v)),
                ('初速', 'speed', 0.6, 1.4, 0.1, lambda v: '%.2f' % v)]
        y = ch * .28
        for name, key, lo, hi, step, fmt in rows:
            label(cx - PS(110), y, name, 13, '#dfe8ff', True)
            label(cx + PS(5), y, fmt(custom[key]), 14, '#ffd45e', True)

            def mk(delta, k=key, a=lo, b=hi, s=step):
                def f():
                    custom[k] = round(clamp(custom[k] + delta, a, b), 2)
                    cfg['cus_' + k] = custom[k]
                    save_json(CFG_PATH, cfg)
                    play('click')
                    ui_custom()
                return f

            new_button(cx + PS(85), y, PS(32), PS(26), '−', mk(-step), False, 13)
            new_button(cx + PS(150), y, PS(32), PS(26), '＋', mk(step), False, 13)
            y += PS(46)
        new_button(cx, ch * .76, PS(150), PS(40), '开始游戏', lambda: start('custom'), True, 14)
        new_button(cx, ch * .87, PS(100), PS(30), '返回', ui_mode, False, 11)

    def ui_skins():
        clear_ui()
        st['ui'] = 'skins'
        cx = cw / 2
        label(cx, ch * .13, '球的皮肤', 20, '#ffffff', True)
        label(cx, ch * .20, '原版 5 个造型，这里全部免费', 10, '#8fa3c8')
        names = ['小圆1', '小方2', '金色飞贼', '地球自转3', '追星人-01']
        y = ch * .44
        for i, nm in enumerate(names):
            x = cx + (i - 2) * PS(88)
            on = (i == st['skin'])
            cv.create_rectangle(x - PS(40), y - PS(40), x + PS(40), y + PS(40),
                                fill='#141232', outline='#ff5ad9' if on else '#3c3a72',
                                width=max(1, int(S * (2 if on else 1))), tags='ui')
            draw_skin_icon(x, y, i)
            label(x, y + PS(52), nm, 9, '#cbd8ff')
            st['buttons'].append((x - PS(40), y - PS(40), x + PS(40), y + PS(40),
                                  lambda k=i: pick_skin(k)))
        new_button(cx, ch * .88, PS(120), PS(32), '选好了', ui_title, True, 12)

    def ui_scores():
        clear_ui()
        st['ui'] = 'scores'
        cx = cw / 2
        label(cx, ch * .12, '排行榜 · 最快通关', 18, '#ffffff', True)
        recs = sorted(load_json(SCORE_PATH, []), key=lambda r: r.get('time', 1e9))[:8]
        if not recs:
            label(cx, ch * .45, '还没有记录，先去玩一局吧', 11, '#8fa3c8')
        else:
            y = ch * .22
            for i, r in enumerate(recs):
                txt = '%d.  %s   %s   %d 关   命 %d' % (
                    i + 1, r.get('mode', ''), fmt_time_long(float(r.get('time', 0))),
                    int(r.get('level', 0)), int(r.get('lives', 0)))
                label(cx, y, txt, 11, '#ffd88a' if i == 0 else '#dfe8ff')
                y += PS(24)
        new_button(cx - PS(70), ch * .84, PS(110), PS(32), '返回', ui_title, True, 12)
        new_button(cx + PS(75), ch * .84, PS(110), PS(32), '清空',
                   lambda: (save_json(SCORE_PATH, []), ui_scores()), False, 11)

    def ui_pause():
        clear_ui()
        st['ui'] = 'pause'
        cx = cw / 2
        # 只盖一块面板，保留后面的游戏画面
        cv.create_rectangle(cx - PS(210), ch * .26, cx + PS(210), ch * .66,
                            fill='#0a0820', outline='#4a4a90', width=2, tags='ui')
        label(cx, ch * .34, '已暂停', 20, '#ffffff', True)
        label(cx, ch * .41, '按 ESC 继续', 11, '#8fa3c8')
        new_button(cx - PS(130), ch * .55, PS(110), PS(34), '继续', ui_resume, True, 12)
        new_button(cx, ch * .55, PS(110), PS(34), '重开本关', restart, False, 11)
        new_button(cx + PS(130), ch * .55, PS(110), PS(34), '主菜单', ui_title, False, 11)

    def ui_result():
        clear_ui()
        st['ui'] = 'result'
        cx = cw / 2
        win = world.over == 'win'
        cv.create_rectangle(0, 0, cw, ch, fill='#06041a', outline='', tags='ui')
        label(cx, ch * .32, '通 关 !' if win else '失 败', 26,
              '#8dffc8' if win else '#ff7b9c', True)
        if win:
            txt = '用时 %s　·　%s　·　%d 关' % (fmt_time_long(world.time),
                                            MODES[world.mode]['name'], world.levels)
        else:
            txt = '已过 %d 关　·　%s　·　用时 %s' % (world.level,
                                                MODES[world.mode]['name'],
                                                fmt_time_long(world.time))
        label(cx, ch * .44, txt, 11, '#cfe0ff')
        new_button(cx - PS(80), ch * .62, PS(130), PS(38), '再来一局',
                   lambda: start(world.mode), True, 13)
        new_button(cx + PS(75), ch * .62, PS(130), PS(38), '主菜单', ui_title, False, 12)

    # ---- 动作 ----
    def start(mode):
        play('click')
        world.start(mode)
        clear_ui()
        cv.delete('deco')
        state['recorded'] = False
        st['ui'] = 'play'

    def restart():
        world.restart_level()
        clear_ui()
        st['ui'] = 'play'

    def ui_resume():
        clear_ui()
        st['ui'] = 'play'

    def pick_skin(i):
        st['skin'] = i
        cfg['skin'] = i
        save_json(CFG_PATH, cfg)
        play('click')
        ui_skins()

    def record_win():
        recs = load_json(SCORE_PATH, [])
        recs.append(dict(name='玩家', mode=MODES[world.mode]['name'],
                         time=round(world.time, 3), level=world.levels,
                         lives=max(0, world.lives)))
        recs.sort(key=lambda r: r.get('time', 1e9))
        save_json(SCORE_PATH, recs[:50])

    # ---- 事件 ----
    def on_click(e):
        for (x0, y0, x1, y1, cb) in list(st['buttons']):
            if x0 <= e.x <= x1 and y0 <= e.y <= y1:
                cb()
                return
        if st['ui'] == 'play':
            st['drag'] = (e.x, e.y, e.x, e.y)

    def on_drag(e):
        if st['drag'] and st['ui'] == 'play':
            x0, y0, _, _ = st['drag']
            st['drag'] = (x0, y0, e.x, e.y)

    def on_release(e):
        st['drag'] = None

    KEYMAP = {'Left': 'left', 'Right': 'right', 'Up': 'up', 'Down': 'down',
              'a': 'left', 'd': 'right', 'w': 'up', 's': 'down',
              'A': 'left', 'D': 'right', 'W': 'up', 'S': 'down'}

    def on_key(e):
        nonlocal mute
        k = e.keysym
        if k in KEYMAP:
            st['keys'].add(KEYMAP[k])
        if k in ('Shift_L', 'Shift_R'):
            st['keys'].add('shift')
        if k == 'Escape':
            if st['ui'] == 'play' and world.playing:
                ui_pause()
            elif st['ui'] == 'pause':
                ui_resume()
        elif k in ('r', 'R') and world.playing and st['ui'] in ('play', 'pause'):
            restart()
        elif k in ('m', 'M'):
            mute = not mute
            cfg['mute'] = mute
            save_json(CFG_PATH, cfg)
            play('click')
        elif k == '8' and st['ui'] == 'play' and world.playing:
            world.level = world.levels
            world.end_game(True)

    def on_key_release(e):
        k = e.keysym
        if k in KEYMAP:
            st['keys'].discard(KEYMAP[k])
        if k in ('Shift_L', 'Shift_R'):
            st['keys'].discard('shift')

    cv.bind('<Button-1>', on_click)
    cv.bind('<B1-Motion>', on_drag)
    cv.bind('<ButtonRelease-1>', on_release)
    root.bind('<KeyPress>', on_key)
    root.bind('<KeyRelease>', on_key_release)

    # ---- 绘制 ----
    def draw_skin_icon(x, y, idx):
        r = PS(15)
        if idx == 0:
            cv.create_oval(x - r, y - r, x + r, y + r, fill='#8ff2ff', outline='#ffffff', tags='ui')
        elif idx == 1:
            cv.create_rectangle(x - r, y - r, x + r, y + r, fill='#39e6a8',
                                outline='#d8fff1', tags='ui')
        elif idx == 2:
            cv.create_oval(x - r * .8, y - r * .8, x + r * .8, y + r * .8,
                           fill='#ffd45e', outline='#fff0b4', tags='ui')
            cv.create_line(x - r, y - PS(4), x - r * 2, y + PS(2),
                           fill='#fff0b4', width=1, tags='ui')
            cv.create_line(x + r, y - PS(4), x + r * 2, y + PS(2),
                           fill='#fff0b4', width=1, tags='ui')
        elif idx == 3:
            cv.create_oval(x - r, y - r, x + r, y + r, fill='#2f7fd8',
                           outline='#8fe0ff', tags='ui')
            cv.create_oval(x - r * .5, y - r * .5, x, y + r * .2, fill='#5adc8c',
                           outline='', tags='ui')
        else:
            pts = []
            for i in range(10):
                a = math.radians(i * 36 - 90)
                rr = r if i % 2 == 0 else r * .45
                pts += [x + math.cos(a) * rr, y + math.sin(a) * rr]
            cv.create_polygon(pts, fill='#ff9bff', outline='#fff3ff', tags='ui')

    def star_points(cx, cy, r_out, r_in, n=5):
        pts = []
        for i in range(n * 2):
            a = math.radians(i * 180.0 / n - 90)
            rr = r_out if i % 2 == 0 else r_in
            pts += [cx + math.cos(a) * rr, cy + math.sin(a) * rr]
        return pts

    def draw_menu_deco(t):
        cv.delete('deco')
        cx, cy = P(RING_CX, RING_CY)
        for i, d in enumerate((58, 110, 162)):
            rr = PS(d)
            cv.create_arc(cx - rr, cy - rr, cx + rr, cy + rr,
                          start=(t * 14 * (1 if i % 2 == 0 else -1) + i * 110) % 360,
                          extent=300, style='arc',
                          outline=hx(mix(RING_COLORS[i], BG_RGB, .55)),
                          width=max(2, int(3 * S)), tags='deco')
        cv.tag_lower('deco')

    def draw_ball():
        bx, by = P(world.ball[0], world.ball[1])
        for i in range(1, len(world.trail)):
            k = 1 - i / len(world.trail)
            tx, ty = P(*world.trail[i])
            r = PS(BALL_R) * k * .9
            cv.create_oval(tx - r, ty - r, tx + r, ty + r,
                           fill=hx(mix(BG_RGB, (127, 240, 255), k * .55)), outline='', tags='fx')
        r = PS(BALL_R)
        cv.create_oval(bx - r * 2.2, by - r * 2.2, bx + r * 2.2, by + r * 2.2,
                       fill='', outline='#17456b', width=1, tags='fx')
        s = st['skin'] % 5
        if s == 0:
            cv.create_oval(bx - r, by - r, bx + r, by + r, fill='#8ff2ff',
                           outline='#ffffff', tags='fx')
        elif s == 1:
            cv.create_rectangle(bx - r, by - r, bx + r, by + r, fill='#39e6a8',
                                outline='#d8fff1', tags='fx')
        elif s == 2:
            cv.create_oval(bx - r * .9, by - r * .9, bx + r * .9, by + r * .9,
                           fill='#ffd45e', outline='#fff0b4', tags='fx')
        elif s == 3:
            cv.create_oval(bx - r, by - r, bx + r, by + r, fill='#2f7fd8',
                           outline='#8fe0ff', tags='fx')
            cv.create_oval(bx - r * .5, by - r * .4, bx + r * .1, by + r * .3,
                           fill='#5adc8c', outline='', tags='fx')
        else:
            cv.create_polygon(star_points(bx, by, r * 1.3, r * .55),
                              fill='#ff9bff', outline='#fff3ff', tags='fx')

    def draw_play():
        cv.delete('fx')
        cx, cy = P(RING_CX, RING_CY)
        for r in reversed(world.rings):
            rr = PS(r['R'])
            col = hx(r['color']) if not r['out'] else hx(mix(r['color'], BG_RGB, .7))
            cv.create_arc(cx - rr, cy - rr, cx + rr, cy + rr,
                          start=r['gap_a'] + r['gap'] / 2, extent=360 - r['gap'],
                          style='arc', outline=col, width=max(2, int(4 * S)), tags='fx')
        gx, gy = P(GOAL_X, GOAL_Y)
        on = world.escaped
        base = (125, 255, 208) if on else (255, 212, 94)
        rr = PS(24 + (3 if on else 0) * math.sin(world.time * 6))
        cv.create_oval(gx - rr, gy - rr, gx + rr, gy + rr,
                       outline=hx(mix(base, BG_RGB, .5)), width=2, tags='fx')
        cv.create_polygon(star_points(gx, gy, PS(22), PS(9)), fill='',
                          outline=hx(base), width=max(2, int(2 * S)), tags='fx')
        cv.create_text(gx, gy + PS(34), text='终点', fill=hx(base), font=F(9, True), tags='fx')
        for p in world.particles:
            px, py = P(p['x'], p['y'])
            pr = PS(p['r'])
            a = clamp(p['life'] / p['max'], 0, 1)
            cv.create_oval(px - pr, py - pr, px + pr, py + pr,
                           fill=hx(mix(BG_RGB, p['color'], a)), outline='', tags='fx')
        draw_ball()

        # 左下角：关卡 / 脱出层数（左上角留给终点，别互相压字）
        cv.create_text(PS(14), ch - PS(52), anchor='sw', tags='fx',
                       text='关卡 %d/%d  ·  %s' % (world.level + 1, world.levels,
                                                 MODES[world.mode]['name']),
                       fill='#dfe8ff', font=F(11, True))
        cv.create_text(PS(14), ch - PS(31), anchor='sw', tags='fx',
                       text='圆环 %d/%d%s' % (world.escaped_n, len(world.rings),
                                            '   已全部脱出！' if world.escaped else ''),
                       fill='#8dffc8' if world.escaped else '#b9c8ee', font=F(10, True))
        if world.mode == 'easy':
            cv.create_text(cw - PS(14), PS(12), anchor='ne', tags='fx',
                           text='❤' * min(max(world.lives, 0), 9),
                           fill='#ff6fb5', font=F(10, True))
        cv.create_text(cw - PS(14), PS(30), anchor='ne', tags='fx',
                       text=fmt_time(world.time), fill='#bff4ff', font=F(11, True))
        cv.create_text(PS(14), ch - PS(10), anchor='sw', tags='fx',
                       text='方向键/WASD 移动 · Shift 慢走 · ESC 暂停',
                       fill='#7f8db0', font=F(8))
        if world.toast_t > 0:
            cv.create_text(cw / 2, ch * .19, text=world.toast_msg,
                           fill='#ffffff', font=F(12, True), tags='fx')
        if world.clear_t > 0:
            cv.create_text(cw / 2, ch * .32, text='过了一关！',
                           fill='#c8ffe0', font=F(16, True), tags='fx')

    # ---- 主循环 ----
    last = [time.perf_counter()]
    t0 = time.perf_counter()
    state = dict(recorded=False)

    def tick():
        now = time.perf_counter()
        dt = min(0.05, now - last[0])
        last[0] = now

        if st['ui'] == 'play':
            if world.playing:
                pointer = None
                if st['drag']:
                    x0, y0, x1, y1 = st['drag']
                    dx, dy = (x1 - x0) / S, -(y1 - y0) / S
                    if math.hypot(dx, dy) > 6:
                        pointer = (dx, dy)
                world.update(dt, st['keys'], pointer)
                for ev in world.events:
                    play(ev)
                world.events.clear()
            draw_play()
            if world.over:
                if world.over == 'win' and not state['recorded']:
                    state['recorded'] = True
                    record_win()
                ui_result()
        elif st['ui'] in ('title', 'howto', 'mode', 'custom', 'skins', 'scores'):
            draw_menu_deco(now - t0)

        root.after(16, tick)

    ui_title()
    root.after(16, tick)
    root.mainloop()


if __name__ == '__main__':
    if '--test' in sys.argv:
        sys.exit(selftest())
    main()