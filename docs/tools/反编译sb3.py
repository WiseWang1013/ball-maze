# -*- coding: utf-8 -*-
"""把 project.json 里的小猫积木翻译成可读的伪代码文本。"""
import json, io, sys

import os
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '原版-project.json')
DST = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '..', '原版积木全文.txt')
P = json.load(open(SRC, encoding='utf-8'))

def lit(v):
    return repr(v)

def field_val(b, name):
    f = b.get('fields', {}).get(name)
    return f[0] if f else '?'

MOTION = {
    'motion_movesteps': '移动 {STEPS} 步',
    'motion_turnright': '右转 {DEGREES} 度',
    'motion_turnleft': '左转 {DEGREES} 度',
    'motion_goto': '移到 {TO}',
    'motion_gotoxy': '移到 x:{X} y:{Y}',
    'motion_glideto': '在 {SECS} 秒内滑行到 {TO}',
    'motion_glidesecstoxy': '在 {SECS} 秒内滑行到 x:{X} y:{Y}',
    'motion_pointindirection': '面向 {DIRECTION} 方向',
    'motion_pointtowards': '面向 {TOWARDS}',
    'motion_changexby': '将x坐标增加 {DX}',
    'motion_setx': '将x坐标设为 {X}',
    'motion_changeyby': '将y坐标增加 {DY}',
    'motion_sety': '将y坐标设为 {Y}',
    'motion_ifonedgebounce': '碰到边缘就反弹',
    'motion_setrotationstyle': '将旋转方式设为 {STYLE}',
    'motion_xposition': 'x坐标',
    'motion_yposition': 'y坐标',
    'motion_direction': '方向',
}
LOOKS = {
    'looks_sayforsecs': '说 {MESSAGE} {SECS} 秒',
    'looks_say': '说 {MESSAGE}',
    'looks_thinkforsecs': '思考 {MESSAGE} {SECS} 秒',
    'looks_think': '思考 {MESSAGE}',
    'looks_switchcostumeto': '换成 {COSTUME} 造型',
    'looks_nextcostume': '下一个造型',
    'looks_switchbackdropto': '换成 {BACKDROP} 背景',
    'looks_nextbackdrop': '下一个背景',
    'looks_changesizeby': '将大小增加 {CHANGE}',
    'looks_setsizeto': '将大小设为 {SIZE}',
    'looks_changeeffectby': '将 {EFFECT} 特效增加 {CHANGE}',
    'looks_seteffectto': '将 {EFFECT} 特效设定为 {VALUE}',
    'looks_cleargraphiceffects': '清除图形特效',
    'looks_show': '显示',
    'looks_hide': '隐藏',
    'looks_gotofrontback': '移到 {FRONT_BACK}',
    'looks_goforwardbackward': '{FORWARD_BACKWARD} {NUM} 层',
    'looks_size': '大小',
    'looks_costumenumbername': '造型 {NUMBER_NAME}',
    'looks_backdropnumbername': '背景 {NUMBER_NAME}',
}
EVENTS = {
    'event_whenflagclicked': '当🚩被点击',
    'event_whenkeypressed': '当按下 {KEY_OPTION} 键',
    'event_whenthisspriteclicked': '当角色被点击',
    'event_whenstageclicked': '当背景被点击',
    'event_whenbackdropswitchesto': '当背景换成 {BACKDROP}',
    'event_whengreaterthan': '当 {WHENGREATERTHANMENU} > {VALUE}',
    'event_whenbroadcastreceived': '当接收到 {BROADCAST_OPTION}',
    'event_broadcast': '广播 {BROADCAST_INPUT}',
    'event_broadcastandwait': '广播 {BROADCAST_INPUT} 并等待',
}
CTRL = {
    'control_wait': '等待 {DURATION} 秒',
    'control_repeat': '重复 {TIMES} 次',
    'control_forever': '重复执行',
    'control_if': '如果 {CONDITION} 那么',
    'control_if_else': '如果 {CONDITION} 那么 / 否则',
    'control_wait_until': '等待直到 {CONDITION}',
    'control_repeat_until': '重复执行直到 {CONDITION}',
    'control_while': '当 {CONDITION} 重复执行',
    'control_stop': '停止 {STOP_OPTION}',
    'control_start_as_clone': '当作为克隆体启动时',
    'control_create_clone_of': '克隆 {CLONE_OPTION}',
    'control_delete_this_clone': '删除此克隆体',
}
SENS = {
    'sensing_touchingobject': '碰到 {TOUCHINGOBJECTMENU} ?',
    'sensing_touchingcolor': '碰到颜色 {COLOR} ?',
    'sensing_coloristouchingcolor': '颜色 {COLOR} 碰到颜色 {COLOR2} ?',
    'sensing_distanceto': '到 {DISTANCETOMENU} 的距离',
    'sensing_askandwait': '询问 {QUESTION} 并等待',
    'sensing_answer': '回答',
    'sensing_keypressed': '按下 {KEY_OPTION} 键?',
    'sensing_mousedown': '按下鼠标?',
    'sensing_mousex': '鼠标x坐标',
    'sensing_mousey': '鼠标y坐标',
    'sensing_loudness': '响度',
    'sensing_timer': '计时器',
    'sensing_resettimer': '计时器归零',
    'sensing_of': '{OBJECT} 的 {PROPERTY}',
    'sensing_current': '当前 {CURRENTMENU}',
    'sensing_dayssince2000': '2000年至今的天数',
    'sensing_username': '用户名',
}
OPS = {
    'operator_add': '{NUM1} + {NUM2}',
    'operator_subtract': '{NUM1} - {NUM2}',
    'operator_multiply': '{NUM1} * {NUM2}',
    'operator_divide': '{NUM1} / {NUM2}',
    'operator_random': '在 {FROM} 和 {TO} 之间取随机数',
    'operator_gt': '{OPERAND1} > {OPERAND2}',
    'operator_lt': '{OPERAND1} < {OPERAND2}',
    'operator_equals': '{OPERAND1} = {OPERAND2}',
    'operator_and': '{OPERAND1} 且 {OPERAND2}',
    'operator_or': '{OPERAND1} 或 {OPERAND2}',
    'operator_not': '不成立 {OPERAND}',
    'operator_join': '连接 {STRING1} {STRING2}',
    'operator_letter_of': ' {STRING} 的第 {LETTER} 个字符',
    'operator_length': '{STRING} 的字符数',
    'operator_contains': '{STRING1} 包含 {STRING2} ?',
    'operator_mod': '{NUM1} 除以 {NUM2} 的余数',
    'operator_round': '四舍五入 {NUM}',
    'operator_mathop': '{NUM} 的 {OPERATOR}',
}
VAR = {
    'data_setvariableto': '将 {VARIABLE} 设为 {VALUE}',
    'data_changevariableby': '将 {VARIABLE} 增加 {VALUE}',
    'data_showvariable': '显示变量 {VARIABLE}',
    'data_hidevariable': '隐藏变量 {VARIABLE}',
    'data_addtolist': '将 {ITEM} 加入 {LIST}',
    'data_deleteoflist': '删除 {LIST} 的第 {INDEX} 项',
    'data_deletealloflist': '删除 {LIST} 的全部项目',
    'data_insertatlist': '在 {LIST} 的第 {INDEX} 项前插入 {ITEM}',
    'data_replaceitemoflist': '将 {LIST} 的第 {INDEX} 项替换为 {ITEM}',
    'data_itemoflist': '{LIST} 的第 {INDEX} 项',
    'data_itemnumoflist': '{LIST} 中第一个 {ITEM} 的位置',
    'data_lengthoflist': '{LIST} 的长度',
    'data_listcontainsitem': '{LIST} 包含 {ITEM} ?',
    'data_showlist': '显示列表 {LIST}',
    'data_hidelist': '隐藏列表 {LIST}',
}
SOUND = {
    'sound_play': '播放声音 {SOUND_MENU} 等待播完',
    'sound_playuntildone': '播放声音 {SOUND_MENU} 等待播完',
    'sound_stopallsounds': '停止所有声音',
    'sound_seteffectto': '将 {EFFECT} 音效设为 {VALUE}',
    'sound_changeeffectby': '将 {EFFECT} 音效增加 {VALUE}',
    'sound_changevolumeby': '将音量增加 {VOLUME}',
    'sound_setvolumeto': '将音量设为 {VOLUME}',
    'sound_volume': '音量',
}
ALL = {}
for d in (MOTION, LOOKS, EVENTS, CTRL, SENS, OPS, VAR, SOUND):
    ALL.update(d)

def menu_label(v):
    """菜单类输入（[1,[...]] 里的 shadow 块）"""
    if isinstance(v, str):
        return v
    return str(v)

class R:
    def __init__(self, blocks):
        self.b = blocks
        self.out = []

    def inp(self, blk, name):
        """返回输入的人话"""
        raw = blk.get('inputs', {}).get(name)
        if raw is None:
            return None
        # raw: [type, ...]
        for item in raw[1:]:
            val = self.item(item)
            if val is not None:
                return val
        return None

    def item(self, it):
        if it is None:
            return None
        if isinstance(it, list):
            t = it[0]
            if t in (4, 5, 6, 7, 8, 9, 10):  # 数字/正数/整数/角度/颜色/字符串/广播
                return str(it[1])
            if t in (11,):
                return '广播:' + str(it[1])
            if t == 12:  # 变量名
                return '变量[' + str(it[1]) + ']'
            if t == 13:  # 列表名
                return '列表[' + str(it[1]) + ']'
            return str(it)
        if isinstance(it, str):
            return self.block_expr(it)
        return str(it)

    def block_expr(self, bid):
        blk = self.b.get(bid)
        if not blk:
            return '<%s>' % bid
        op = blk['opcode']
        # 菜单/影子块直接就一个字段
        tpl = ALL.get(op)
        if tpl is None:
            fields = blk.get('fields', {})
            if fields and not blk.get('inputs'):
                vals = [str(v[0]) for v in fields.values()]
                return '·'.join(vals)
            return '%s(?)' % op
        s = tpl
        for name in list(blk.get('inputs', {}).keys()):
            v = self.inp(blk, name)
            s = s.replace('{%s}' % name, v if v is not None else '空')
        for name in list(blk.get('fields', {}).keys()):
            s = s.replace('{%s}' % name, str(field_val(blk, name)))
        # 没被替换的占位符去掉
        import re
        s = re.sub(r'\{[A-Z_0-9]+\}', '?', s)
        return s

    def script(self, bid, depth=0):
        pad = '    ' * depth
        while bid:
            blk = self.b.get(bid)
            if not blk or not isinstance(blk, dict):
                break
            op = blk['opcode']
            head = self.block_expr(bid)
            # 控制块：先打印头，再递归 substack
            self.out.append(pad + head)
            for sub in ('SUBSTACK', 'SUBSTACK2'):
                if sub in blk.get('inputs', {}):
                    raw = blk['inputs'][sub]
                    target = None
                    for item in raw[1:]:
                        if isinstance(item, str):
                            target = item
                    if sub == 'SUBSTACK2':
                        self.out.append(pad + '否则:')
                    self.script(target, depth + 1)
            bid = blk.get('next')
        return

def main():
    out = io.StringIO()
    st = P['targets'][0]
    out.write('===== 全局变量 =====\n')
    for vid, arr in st.get('variables', {}).items():
        out.write('  %s = %r\n' % (arr[0], arr[1]))
    for lid, arr in st.get('lists', {}).items():
        out.write('  列表 %s = %r\n' % (arr[0], arr[1]))
    for t in P['targets']:
        out.write('\n\n===== 角色: %s =====\n' % t['name'])
        out.write('  造型: %s\n' % ', '.join(c['name'] for c in t.get('costumes', [])))
        bl = t.get('blocks', {})
        tops = [bid for bid, b in bl.items() if isinstance(b, dict) and b.get('topLevel')]
        tops.sort(key=lambda bid: (bl[bid].get('y', 0), bl[bid].get('x', 0)))
        for bid in tops:
            r = R(bl)
            r.script(bid, 0)
            out.write('\n  [脚本 @%s]\n' % bid)
            for line in r.out:
                out.write('  ' + line + '\n')
    open(DST, 'w', encoding='utf-8').write(out.getvalue())
    print('lines', out.getvalue().count('\n'))

main()
