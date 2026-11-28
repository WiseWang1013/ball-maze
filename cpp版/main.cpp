// 小球闯迷宫 · 逃脱圆圈迷宫 —— C++ (Win32 / GDI) 版
// 原版：王智涵 的小码王 Scratch3 作品《小球闯迷宫 4.1》
//
// 编译（MSVC）：
//   call "…\VC\Auxiliary\Build\vcvars64.bat"
//   cl /nologo /EHsc /O2 /utf-8 main.cpp /Fe:game.exe /link /SUBSYSTEM:WINDOWS user32.lib gdi32.lib
//
// 只依赖 Win32 API，无第三方库。

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <windowsx.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <vector>
#include <string>

// ------------------------------------------------------------------ 常量
static const double W = 480.0, H = 360.0;
static const double RING_CX = 0.0, RING_CY = 9.0;
static const double GOAL_X = -195.0, GOAL_Y = 129.0, GOAL_BOX = 20.0;
static const double BALL_R = 5.0;
static const double BALL_SPEED = 200.0;
static const double RING_BAND = 9.0;
static const double RING_MIN_R = 26.0, RING_MAX_R = 162.0;
static const double TURN_DEG = 7.0;
static const double TICK_K = 0.35;
static const double PI = 3.14159265358979;

static int SCALE = 2;
static int CW = 960, CH = 720;

struct RGBc { int r, g, b; };
static const RGBc RING_COLORS[5] = {
    {255, 43, 214}, {56, 232, 255}, {166, 124, 255}, {255, 212, 94}, {77, 255, 158}
};
static const RGBc BG = {6, 4, 18};

static COLORREF C(RGBc c) { return RGB(c.r, c.g, c.b); }
static COLORREF Mix(RGBc a, RGBc b, double t) {
    return RGB((int)(a.r * (1 - t) + b.r * t + .5),
               (int)(a.g * (1 - t) + b.g * t + .5),
               (int)(a.b * (1 - t) + b.b * t + .5));
}
static double Clamp(double v, double a, double b) { return v < a ? a : (v > b ? b : v); }
static double Rand(double a, double b) { return a + (b - a) * (rand() / (double)RAND_MAX); }
static double AngDiff(double a, double b) {
    double d = fmod(a - b, 360.0);
    if (d >= 180.0) d -= 360.0;
    if (d < -180.0) d += 360.0;
    return d;
}

// ------------------------------------------------------------------ 模式
struct ModeDef { const wchar_t* name; int levels, lives, rings; };
enum { M_EASY = 0, M_HARD, M_EXTREME, M_CUSTOM, M_COUNT };
static const ModeDef MODES[M_COUNT] = {
    {L"简单", 6, 9, 4},
    {L"困难", 32, 1, 5},
    {L"极限", 1, 1, 5},
    {L"自定义", 3, 1, 4},
};

// ------------------------------------------------------------------ 世界
struct Ring { double R, gap, gapA, omega, prevD; int dir; RGBc color; bool out; };
struct Particle { double x, y, vx, vy, life, max, r; RGBc color; };

struct World {
    int mode = M_EASY;
    int level = 0, levels = 6, lives = 9;
    double speed0 = 1.0, speed = 1.0, time = 0.0;
    bool playing = false;
    std::vector<Ring> rings;
    double bx = RING_CX, by = RING_CY;
    std::vector<std::pair<double, double> > trail;
    std::vector<Particle> parts;
    double invuln = 0, deadT = 0, clearT = 0, toastT = 0;
    bool deathPending = false;
    int escapedN = 0;
    bool escaped = false;
    int over = 0;
    std::wstring toast;
    int cusRings = 4, cusLevels = 3;
    double cusSpeed = 1.0;

    int ringCount() const { return mode == M_CUSTOM ? cusRings : MODES[mode].rings; }

    void MakeRings() {
        int n = ringCount();
        double minR = (n >= 5) ? RING_MIN_R : (n == 4 ? 42.0 : 58.0);
        double step = (n <= 1) ? 0.0 : (RING_MAX_R - minR) / (n - 1);
        rings.clear();
        for (int i = 0; i < n; i++) {
            Ring r;
            r.R = floor(minR + step * i + .5);
            int out = n - 1 - i;
            double g = 74 + (RING_MAX_R - r.R) * 0.16 - level * 1.5;
            r.gap = Clamp(floor(g + .5), 52, 94);
            r.dir = (out % 2 == 0) ? 1 : -1;
            r.color = RING_COLORS[out % 5];
            double tick = (mode == M_EXTREME) ? (0.34 + out * 0.05)
                                              : speed * (1 + (i % 3) * 0.12);
            tick = Clamp(tick * TICK_K, 0.09, 1.8);
            r.omega = TURN_DEG / tick;
            r.gapA = Rand(0, 360);
            r.prevD = -1;
            r.out = false;
            rings.push_back(r);
        }
        escapedN = 0; escaped = false;
    }

    void ResetBall() { bx = RING_CX; by = RING_CY; trail.clear(); invuln = 0.9; }

    void Start(int m) {
        mode = m;
        levels = (m == M_CUSTOM) ? cusLevels : MODES[m].levels;
        level = 0;
        lives = MODES[m].lives;
        speed0 = (m == M_CUSTOM) ? cusSpeed : 1.0;
        speed = speed0;
        time = 0;
        deadT = 0; clearT = 0; invuln = 0; deathPending = false;
        over = 0; parts.clear(); toastT = 0;
        playing = true;
        MakeRings();
        ResetBall();
    }

    void RestartLevel() {
        deadT = 0; deathPending = false; clearT = 0; invuln = 0;
        speed = speed0;
        MakeRings();
        ResetBall();
    }

    void Toast(const wchar_t* s) { toast = s; toastT = 1.6; }

    void Burst(double x, double y, int n, RGBc col) {
        for (int i = 0; i < n; i++) {
            double a = Rand(0, 2 * PI), sp = Rand(40, 190);
            Particle p;
            p.x = x; p.y = y; p.vx = cos(a) * sp; p.vy = sin(a) * sp;
            p.life = p.max = Rand(.35, .8);
            p.color = col; p.r = Rand(1.0, 2.6);
            parts.push_back(p);
        }
    }

    void Die() {
        deadT = 0.65; deathPending = true; invuln = 1.0;
        Burst(bx, by, 22, RGBc{255, 79, 168});
        lives--;
    }

    void LevelClear() {
        level++;
        Burst(GOAL_X, GOAL_Y, 28, RGBc{255, 212, 94});
        if (level >= levels) { playing = false; over = 1; return; }
        clearT = 1.4;
        speed = (speed > 0.2) ? speed - 0.1 : 0.2;
        MakeRings();
        ResetBall();
        wchar_t buf[64];
        swprintf(buf, 64, L"第 %d 关 · 圆环加速", level + 1);
        toast = buf; toastT = 1.6;
    }

    bool HitsRing(const Ring& r, double rd) const {
        if (fabs(rd - r.R) > RING_BAND) return false;
        double ang = atan2(by - RING_CY, bx - RING_CX) * 180.0 / PI;
        double tol = asin(Clamp((BALL_R + 4.0) / (r.R > 1 ? r.R : 1), 0, 1)) * 180.0 / PI;
        return fabs(AngDiff(ang, r.gapA)) > (r.gap / 2 - tol);
    }

    void Update(double dt, bool left, bool right, bool up, bool down, bool shift) {
        if (toastT > 0) toastT = (toastT > dt) ? toastT - dt : 0;
        if (clearT > 0) clearT = (clearT > dt) ? clearT - dt : 0;
        for (size_t i = 0; i < parts.size();) {
            Particle& p = parts[i];
            p.x += p.vx * dt; p.y += p.vy * dt; p.life -= dt;
            p.vx *= .98; p.vy *= .98;
            if (p.life <= 0) parts.erase(parts.begin() + i); else i++;
        }
        if (!playing) return;

        time += dt;
        if (deadT > 0) deadT = (deadT > dt) ? deadT - dt : 0;
        if (invuln > 0) invuln = (invuln > dt) ? invuln - dt : 0;

        if (deathPending && deadT <= 0) {
            deathPending = false;
            if (lives <= 0) { playing = false; over = 2; return; }
            ResetBall();
            Toast(L"命 -1 · 回到中心");
        }

        for (size_t i = 0; i < rings.size(); i++)
            rings[i].gapA = fmod(rings[i].gapA + rings[i].dir * rings[i].omega * dt + 360.0, 360.0);

        double ix = 0, iy = 0, spd = BALL_SPEED;
        if (left) ix -= 1;
        if (right) ix += 1;
        if (up) iy += 1;
        if (down) iy -= 1;
        if (shift) spd *= 0.35;
        if (deadT > 0) { ix = iy = 0; }

        double n = sqrt(ix * ix + iy * iy);
        if (n > 0) {
            ix /= n; iy /= n;
            bx = Clamp(bx + ix * spd * dt, -W / 2 + 6, W / 2 - 6);
            by = Clamp(by + iy * spd * dt, -H / 2 + 6, H / 2 - 6);
        }

        trail.insert(trail.begin(), std::make_pair(bx, by));
        if (trail.size() > 14) trail.pop_back();

        double rd = sqrt((bx - RING_CX) * (bx - RING_CX) + (by - RING_CY) * (by - RING_CY));
        for (size_t i = 0; i < rings.size(); i++) rings[i].prevD = rd;

        int nOut = 0;
        for (size_t i = 0; i < rings.size(); i++) {
            rings[i].out = rd > rings[i].R + RING_BAND;
            if (rings[i].out) nOut++;
        }
        escapedN = nOut;
        bool allOut = !rings.empty() && nOut == (int)rings.size();
        if (allOut && !escaped) { escaped = true; Toast(L"全部圆环已脱出 · 冲向终点！"); }
        else if (!allOut) escaped = false;

        if (deadT > 0) return;

        if (invuln <= 0) {
            for (size_t i = 0; i < rings.size(); i++) {
                if (HitsRing(rings[i], rd)) { Die(); return; }
            }
        }

        if (fabs(bx - GOAL_X) < GOAL_BOX && fabs(by - GOAL_Y) < GOAL_BOX && escaped) LevelClear();
    }
};

// ------------------------------------------------------------------ 绘制
static World g_world;
static HDC g_mem = nullptr;
static HBITMAP g_bmp = nullptr;
static HFONT g_font = nullptr, g_fontB = nullptr;
static bool g_keys[5] = {false};
static int g_ui = 0;   // 0 title 1 howto 2 mode 3 custom 4 play 5 pause 6 result
static double g_t = 0;
static LARGE_INTEGER g_freq, g_last;

struct Btn { RECT rc; int id; };
static std::vector<Btn> g_btns;

static void AddBtn(int x, int y, int w, int h, int id) {
    Btn b; b.rc.left = x; b.rc.top = y; b.rc.right = x + w; b.rc.bottom = y + h; b.id = id;
    g_btns.push_back(b);
}
static POINT P(double x, double y) {
    POINT p; p.x = (LONG)((W / 2 + x) * SCALE); p.y = (LONG)((H / 2 - y) * SCALE);
    return p;
}

static void Fill(HDC dc, int x, int y, int w, int h, COLORREF c) {
    HBRUSH b = CreateSolidBrush(c);
    RECT r; r.left = x; r.top = y; r.right = x + w; r.bottom = y + h;
    FillRect(dc, &r, b);
    DeleteObject(b);
}
static void Frame(HDC dc, int x, int y, int w, int h, COLORREF c) {
    HPEN p = CreatePen(PS_SOLID, 2, c);
    HGDIOBJ op = SelectObject(dc, p);
    HGDIOBJ ob = SelectObject(dc, GetStockObject(NULL_BRUSH));
    Rectangle(dc, x, y, x + w, y + h);
    SelectObject(dc, ob); SelectObject(dc, op);
    DeleteObject(p);
}
static HFONT FontOf(int size, bool bold) {
    static std::vector<int> keys;
    static std::vector<HFONT> fonts;
    int px = (int)(size * SCALE / 2.0);
    if (px < 10) px = 10;
    int key = px * 2 + (bold ? 1 : 0);
    for (size_t i = 0; i < keys.size(); i++)
        if (keys[i] == key) return fonts[i];
    HFONT f = CreateFontW(-px, 0, 0, 0, bold ? FW_BOLD : FW_NORMAL, 0, 0, 0,
                          DEFAULT_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS,
                          CLEARTYPE_QUALITY, DEFAULT_PITCH, L"Microsoft YaHei");
    keys.push_back(key);
    fonts.push_back(f);
    return f;
}

static void TextBox(HDC dc, int cx, int cy, const wchar_t* s, int size, COLORREF c,
                    bool bold, UINT align) {
    HFONT f = FontOf(size, bold);
    HGDIOBJ old = SelectObject(dc, f);
    SetTextColor(dc, c);
    SetBkMode(dc, TRANSPARENT);
    RECT r;
    r.top = cy - size; r.bottom = cy + size;
    if (align == DT_LEFT) { r.left = cx; r.right = cx + 1200; }
    else if (align == DT_RIGHT) { r.left = cx - 1200; r.right = cx; }
    else { r.left = cx - 1200; r.right = cx + 1200; }
    DrawTextW(dc, s, -1, &r, DT_SINGLELINE | DT_VCENTER | align | DT_NOPREFIX);
    SelectObject(dc, old);
}
static void TextC(HDC dc, int cx, int cy, const wchar_t* s, int size, COLORREF c, bool bold) {
    TextBox(dc, cx, cy, s, size, c, bold, DT_CENTER);
}

static void Btn(HDC dc, int cx, int cy, int w, int h, const wchar_t* label, int id, bool primary) {
    int x = cx - w / 2, y = cy - h / 2;
    Fill(dc, x, y, w, h, primary ? RGB(255, 63, 208) : RGB(35, 32, 72));
    Frame(dc, x, y, w, h, RGB(141, 140, 224));
    TextC(dc, cx, cy, label, 20, RGB(255, 255, 255), true);
    AddBtn(x, y, w, h, id);
}

static void ArcRing(HDC dc, double R, double gapA, double gap, COLORREF col, int width, bool dim) {
    POINT c = P(RING_CX, RING_CY);
    int r = (int)(R * SCALE);
    double a0 = (gapA + gap / 2) * PI / 180.0;
    int sx = c.x + (int)(cos(a0) * r), sy = c.y - (int)(sin(a0) * r);
    HPEN pen = CreatePen(PS_SOLID, width * SCALE, col);
    HGDIOBJ old = SelectObject(dc, pen);
    MoveToEx(dc, sx, sy, nullptr);
    AngleArc(dc, c.x, c.y, r, (FLOAT)(gapA + gap / 2), (FLOAT)(360 - gap));
    SelectObject(dc, old);
    DeleteObject(pen);
    if (!dim) {
        HPEN p2 = CreatePen(PS_SOLID, 1, RGB(255, 255, 255));
        HGDIOBJ o2 = SelectObject(dc, p2);
        MoveToEx(dc, sx, sy, nullptr);
        AngleArc(dc, c.x, c.y, r, (FLOAT)(gapA + gap / 2), (FLOAT)(360 - gap));
        SelectObject(dc, o2);
        DeleteObject(p2);
    }
}

static void StarShape(HDC dc, int cx, int cy, int rOut, int rIn, COLORREF col, int width) {
    POINT pts[11];
    for (int i = 0; i < 10; i++) {
        double a = (i * 36 - 90) * PI / 180.0;
        double rr = (i % 2 == 0) ? rOut : rIn;
        pts[i].x = cx + (LONG)(cos(a) * rr);
        pts[i].y = cy + (LONG)(sin(a) * rr);
    }
    pts[10] = pts[0];
    HPEN pen = CreatePen(PS_SOLID, width, col);
    HGDIOBJ op = SelectObject(dc, pen);
    HGDIOBJ ob = SelectObject(dc, GetStockObject(NULL_BRUSH));
    Polyline(dc, pts, 11);
    SelectObject(dc, ob); SelectObject(dc, op);
    DeleteObject(pen);
}

static void Dot(HDC dc, int x, int y, int r, COLORREF c) {
    HBRUSH b = CreateSolidBrush(c);
    HGDIOBJ ob = SelectObject(dc, b);
    HGDIOBJ op = SelectObject(dc, GetStockObject(NULL_PEN));
    Ellipse(dc, x - r, y - r, x + r, y + r);
    SelectObject(dc, op); SelectObject(dc, ob);
    DeleteObject(b);
}

static void DrawStars(HDC dc) {
    srand(7);
    for (int i = 0; i < 140; i++) {
        int x = rand() % CW, y = rand() % CH;
        int r = (rand() % 10 < 8) ? 1 : 2;
        COLORREF c = (rand() % 4 == 0) ? RGB(191, 230, 255) : RGB(255, 255, 255);
        Dot(dc, x, y, r, c);
    }
}

static void DrawDeco(HDC dc) {
    for (int i = 0; i < 3; i++) {
        double R = (i == 0) ? 58 : (i == 1 ? 110 : 162);
        double a = g_t * 14 * (i % 2 == 0 ? 1 : -1) + i * 110;
        POINT c = P(RING_CX, RING_CY);
        HPEN pen = CreatePen(PS_SOLID, 3, Mix(RING_COLORS[i], BG, .55));
        HGDIOBJ old = SelectObject(dc, pen);
        int rr = (int)(R * SCALE);
        MoveToEx(dc, c.x + (int)(cos(a * PI / 180.0) * rr), c.y - (int)(sin(a * PI / 180.0) * rr), nullptr);
        AngleArc(dc, c.x, c.y, rr, (FLOAT)a, 300);
        SelectObject(dc, old);
        DeleteObject(pen);
    }
}

static const wchar_t* ModeName() { return MODES[g_world.mode].name; }

static void DrawGame(HDC dc) {
    wchar_t buf[128];
    for (int i = (int)g_world.rings.size() - 1; i >= 0; i--) {
        Ring& r = g_world.rings[i];
        ArcRing(dc, r.R, r.gapA, r.gap, r.out ? Mix(r.color, BG, .7) : C(r.color), 4, r.out);
    }
    POINT gp = P(GOAL_X, GOAL_Y);
    bool on = g_world.escaped;
    COLORREF gc = on ? RGB(125, 255, 208) : RGB(255, 212, 94);
    StarShape(dc, gp.x, gp.y, (int)(22 * SCALE), (int)(9 * SCALE), gc, 3);
    TextC(dc, gp.x, gp.y + (int)(34 * SCALE), L"终点", 15, gc, true);

    for (size_t i = 0; i < g_world.parts.size(); i++) {
        Particle& p = g_world.parts[i];
        POINT q = P(p.x, p.y);
        Dot(dc, q.x, q.y, (int)(p.r * SCALE), Mix(BG, p.color, Clamp(p.life / p.max, 0, 1)));
    }
    for (int i = (int)g_world.trail.size() - 1; i >= 1; i--) {
        double k = 1 - i / (double)g_world.trail.size();
        POINT q = P(g_world.trail[i].first, g_world.trail[i].second);
        int pr = (int)(BALL_R * SCALE * k * .9);
        if (pr < 1) continue;
        Dot(dc, q.x, q.y, pr, Mix(BG, RGBc{127, 240, 255}, k * .55));
    }
    POINT bp = P(g_world.bx, g_world.by);
    int br = (int)(BALL_R * SCALE);
    Dot(dc, bp.x, bp.y, br + 1, RGB(23, 69, 107));
    Dot(dc, bp.x, bp.y, br, RGB(143, 242, 255));

    swprintf(buf, 128, L"关卡 %d/%d  ·  %s", g_world.level + 1, g_world.levels, ModeName());
    TextBox(dc, 20, CH - (int)(52 * SCALE), buf, 18, RGB(223, 232, 255), true, DT_LEFT);
    swprintf(buf, 128, L"圆环 %d/%d%s", g_world.escapedN, (int)g_world.rings.size(),
             g_world.escaped ? L"   已全部脱出！" : L"");
    TextBox(dc, 20, CH - (int)(31 * SCALE), buf, 16,
            g_world.escaped ? RGB(141, 255, 200) : RGB(185, 200, 238), true, DT_LEFT);
    TextBox(dc, 20, CH - (int)(10 * SCALE), L"方向键/WASD 移动 · Shift 慢走 · ESC 暂停",
            13, RGB(127, 141, 176), false, DT_LEFT);
    if (g_world.mode == M_EASY) {
        swprintf(buf, 128, L"%d 命", g_world.lives);
        TextBox(dc, CW - 20, (int)(14 * SCALE), buf, 16, RGB(255, 111, 181), true, DT_RIGHT);
    }
    int sec = (int)g_world.time;
    swprintf(buf, 128, L"%02d:%04.1f", sec / 60, g_world.time - (sec / 60) * 60);
    TextBox(dc, CW - 20, (int)(32 * SCALE), buf, 16, RGB(191, 244, 255), true, DT_RIGHT);
    if (g_world.toastT > 0)
        TextC(dc, CW / 2, (int)(CH * .18), g_world.toast.c_str(), 22, RGB(255, 255, 255), true);
    if (g_world.clearT > 0)
        TextC(dc, CW / 2, (int)(CH * .30), L"过了一关！", 28, RGB(200, 255, 224), true);
}

static void DrawUI(HDC dc) {
    g_btns.clear();
    wchar_t buf[128];
    if (g_ui == 0) {
        TextC(dc, CW / 2, (int)(CH * .16), L"S C R A T C H   ·   R E M A K E", 14, RGB(143, 182, 255), false);
        TextC(dc, CW / 2, (int)(CH * .26), L"小球闯迷宫", 48, RGB(255, 255, 255), true);
        TextC(dc, CW / 2, (int)(CH * .37), L"逃脱圆圈迷宫 · 正式版　C++ 重制", 18, RGB(143, 163, 200), false);
        Btn(dc, CW / 2, (int)(CH * .55), 300, 84, L"开始游戏", 100, true);
        Btn(dc, CW / 2 - 130, (int)(CH * .72), 240, 64, L"游戏说明", 101, false);
        Btn(dc, CW / 2 + 130, (int)(CH * .72), 240, 64, L"退出", 103, false);
        TextC(dc, CW / 2, (int)(CH * .88), L"原版：小码王 Scratch3 作品《小球闯迷宫 4.1》",
              13, RGB(110, 127, 163), false);
    } else if (g_ui == 1) {
        TextC(dc, CW / 2, (int)(CH * .10), L"怎么玩", 36, RGB(255, 255, 255), true);
        const wchar_t* lines[] = {
            L"· 小球困在迷宫中心的旋转圆环里（简单 4 圈、困难/极限 5 圈、自定义 3~5 圈）。",
            L"· 方向键 / WASD 八方向移动；按住 Shift 慢走微调。",
            L"· 每层环有一个缺口，等缺口转过来钻出去；碰到圆环就死。",
            L"· 左下角「圆环 2/5」自动统计脱出了几层，已脱出的环会变暗。",
            L"· 全部脱出后终点变绿，跑到左上角终点即过关；每过一关圆环更快。",
            L"· ESC 暂停，R 重开本关；按 8 直接通关（原版彩蛋）。",
        };
        for (int i = 0; i < 6; i++)
            TextC(dc, CW / 2, (int)(CH * (.22 + i * .075)), lines[i], 16, RGB(207, 220, 255), false);
        Btn(dc, CW / 2, (int)(CH * .86), 220, 64, L"返回", 110, true);
    } else if (g_ui == 2) {
        TextC(dc, CW / 2, (int)(CH * .10), L"选择模式", 36, RGB(255, 255, 255), true);
        TextC(dc, CW / 2, (int)(CH * .18), L"（点卡片开始）", 14, RGB(143, 163, 200), false);
        const wchar_t* names[4] = {L"简单", L"困难", L"极限", L"自定义"};
        const wchar_t* desc[4] = {L"6 关 9 命 · 4 圈", L"32 关 1 命 · 5 圈",
                                  L"1 关极速 · 5 圈", L"圈数/关卡/初速"};
        for (int i = 0; i < 4; i++) {
            int bw = 192, bh = 180;
            int x = (CW - (4 * bw + 3 * 24)) / 2 + i * (bw + 24);   // 左边界，别按中心算
            int y = (int)(CH * .40) - bh / 2;
            Fill(dc, x, y, bw, bh, RGB(27, 26, 62));
            Frame(dc, x, y, bw, bh, RGB(90, 90, 168));
            TextC(dc, x + bw / 2, y + 46, names[i], 26, RGB(255, 255, 255), true);
            TextC(dc, x + bw / 2, y + 112, desc[i], 13, RGB(143, 163, 200), false);
            AddBtn(x, y, bw, bh, 120 + i);
        }
        Btn(dc, CW / 2, (int)(CH * .86), 220, 64, L"返回", 110, false);
    } else if (g_ui == 3) {
        TextC(dc, CW / 2, (int)(CH * .10), L"自定义", 36, RGB(255, 255, 255), true);
        const wchar_t* nm[3] = {L"圈数", L"关卡", L"初速"};
        for (int i = 0; i < 3; i++) {
            int y = (int)(CH * (.26 + i * .12));
            TextC(dc, CW / 2 - 200, y, nm[i], 20, RGB(223, 232, 255), true);
            if (i == 0) swprintf(buf, 128, L"%d", g_world.cusRings);
            else if (i == 1) swprintf(buf, 128, L"%d", g_world.cusLevels);
            else swprintf(buf, 128, L"%.2f", g_world.cusSpeed);
            TextC(dc, CW / 2, y, buf, 22, RGB(255, 212, 94), true);
            Btn(dc, CW / 2 + 120, y, 64, 52, L"−", 130 + i * 2, false);
            Btn(dc, CW / 2 + 210, y, 64, 52, L"＋", 131 + i * 2, false);
        }
        Btn(dc, CW / 2, (int)(CH * .74), 300, 80, L"开始游戏", 140, true);
        Btn(dc, CW / 2, (int)(CH * .88), 200, 56, L"返回", 110, false);
    } else if (g_ui == 4) {
        DrawGame(dc);
    } else if (g_ui == 5) {
        Fill(dc, CW / 2 - 420, CH / 2 - 240, 840, 480, RGB(10, 8, 32));
        Frame(dc, CW / 2 - 420, CH / 2 - 240, 840, 480, RGB(74, 74, 144));
        TextC(dc, CW / 2, (int)(CH * .32), L"已暂停", 40, RGB(255, 255, 255), true);
        TextC(dc, CW / 2, (int)(CH * .42), L"按 ESC 继续", 16, RGB(143, 163, 200), false);
        Btn(dc, CW / 2 - 260, (int)(CH * .56), 220, 64, L"继续", 150, true);
        Btn(dc, CW / 2, (int)(CH * .56), 220, 64, L"重开本关", 151, false);
        Btn(dc, CW / 2 + 260, (int)(CH * .56), 220, 64, L"主菜单", 152, false);
    } else if (g_ui == 6) {
        Fill(dc, 0, 0, CW, CH, RGB(6, 4, 26));
        bool win = g_world.over == 1;
        TextC(dc, CW / 2, (int)(CH * .28), win ? L"通 关 !" : L"失 败", 56,
              win ? RGB(141, 255, 200) : RGB(255, 123, 156), true);
        int sec = (int)g_world.time;
        swprintf(buf, 128, L"用时 %02d:%06.3f　·　%s　·　%d 关", sec / 60,
                 g_world.time - (sec / 60) * 60, ModeName(),
                 win ? g_world.levels : g_world.level);
        TextC(dc, CW / 2, (int)(CH * .44), buf, 18, RGB(207, 224, 255), false);
        Btn(dc, CW / 2 - 160, (int)(CH * .62), 260, 76, L"再来一局", 160, true);
        Btn(dc, CW / 2 + 150, (int)(CH * .62), 260, 76, L"主菜单", 152, false);
    }
}

static void Render(HDC dc) {
    Fill(dc, 0, 0, CW, CH, RGB(6, 4, 18));
    DrawStars(dc);
    if (g_ui <= 3) DrawDeco(dc);      // 装饰环只在菜单里出现，别盖到游戏里
    DrawUI(dc);
}

static void OnButton(int id) {
    switch (id) {
    case 100: g_ui = 2; break;
    case 101: g_ui = 1; break;
    case 102: if (g_world.playing) { g_world.RestartLevel(); g_ui = 4; } break;
    case 103: PostQuitMessage(0); break;
    case 110: g_ui = 0; break;
    case 120: g_world.Start(M_EASY); g_ui = 4; break;
    case 121: g_world.Start(M_HARD); g_ui = 4; break;
    case 122: g_world.Start(M_EXTREME); g_ui = 4; break;
    case 123: g_ui = 3; break;
    case 130: g_world.cusRings = (int)Clamp(g_world.cusRings - 1, 3, 5); break;
    case 131: g_world.cusRings = (int)Clamp(g_world.cusRings + 1, 3, 5); break;
    case 132: g_world.cusLevels = (int)Clamp(g_world.cusLevels - 1, 1, 12); break;
    case 133: g_world.cusLevels = (int)Clamp(g_world.cusLevels + 1, 1, 12); break;
    case 134: g_world.cusSpeed = Clamp(g_world.cusSpeed - 0.1, 0.6, 1.4); break;
    case 135: g_world.cusSpeed = Clamp(g_world.cusSpeed + 0.1, 0.6, 1.4); break;
    case 140: g_world.Start(M_CUSTOM); g_ui = 4; break;
    case 150: g_ui = 4; break;
    case 151: g_world.RestartLevel(); g_ui = 4; break;
    case 152: g_world.playing = false; g_ui = 0; break;
    case 160: g_world.Start(g_world.mode); g_ui = 4; break;
    }
}

static LRESULT CALLBACK WndProc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    switch (msg) {
    case WM_CREATE: {
        LARGE_INTEGER q; QueryPerformanceFrequency(&q); g_freq = q;
        QueryPerformanceCounter(&g_last);
        SetTimer(hwnd, 1, 16, nullptr);
        return 0;
    }
    case WM_TIMER: {
        LARGE_INTEGER now; QueryPerformanceCounter(&now);
        double dt = (now.QuadPart - g_last.QuadPart) / (double)g_freq.QuadPart;
        g_last = now;
        if (dt > 0.05) dt = 0.05;
        if (dt < 0) dt = 0;
        g_t += dt;
        if (g_ui == 4) {
            g_world.Update(dt, g_keys[0], g_keys[1], g_keys[2], g_keys[3], g_keys[4]);
            if (g_world.over) g_ui = 6;
        }
        InvalidateRect(hwnd, nullptr, FALSE);
        return 0;
    }
    case WM_ERASEBKGND:
        return 1;
    case WM_PAINT: {
        PAINTSTRUCT ps;
        HDC dc = BeginPaint(hwnd, &ps);
        if (!g_mem) {
            HDC screen = GetDC(hwnd);
            g_mem = CreateCompatibleDC(screen);
            g_bmp = CreateCompatibleBitmap(screen, CW, CH);
            SelectObject(g_mem, g_bmp);
            ReleaseDC(hwnd, screen);
        }
        Render(g_mem);
        BitBlt(dc, 0, 0, CW, CH, g_mem, 0, 0, SRCCOPY);
        EndPaint(hwnd, &ps);
        return 0;
    }
    case WM_KEYDOWN: {
        switch (wp) {
        case VK_LEFT: case 'A': g_keys[0] = true; break;
        case VK_RIGHT: case 'D': g_keys[1] = true; break;
        case VK_UP: case 'W': g_keys[2] = true; break;
        case VK_DOWN: case 'S': g_keys[3] = true; break;
        case VK_SHIFT: case VK_LSHIFT: case VK_RSHIFT: g_keys[4] = true; break;
        case VK_ESCAPE:
            if (g_ui == 4) g_ui = 5;
            else if (g_ui == 5) g_ui = 4;
            break;
        case 'R':
            if (g_ui == 4 || g_ui == 5) { g_world.RestartLevel(); g_ui = 4; }
            break;
        case '8':
            if (g_ui == 4 && g_world.playing) {
                g_world.level = g_world.levels;
                g_world.playing = false;
                g_world.over = 1;
                g_ui = 6;
            }
            break;
        }
        InvalidateRect(hwnd, nullptr, FALSE);
        return 0;
    }
    case WM_KEYUP: {
        switch (wp) {
        case VK_LEFT: case 'A': g_keys[0] = false; break;
        case VK_RIGHT: case 'D': g_keys[1] = false; break;
        case VK_UP: case 'W': g_keys[2] = false; break;
        case VK_DOWN: case 'S': g_keys[3] = false; break;
        case VK_SHIFT: case VK_LSHIFT: case VK_RSHIFT: g_keys[4] = false; break;
        }
        return 0;
    }
    case WM_LBUTTONDOWN: {
        int x = GET_X_LPARAM(lp), y = GET_Y_LPARAM(lp);
        for (int i = (int)g_btns.size() - 1; i >= 0; i--) {
            const RECT& r = g_btns[i].rc;
            if (x >= r.left && x < r.right && y >= r.top && y < r.bottom) {
                OnButton(g_btns[i].id);
                break;
            }
        }
        InvalidateRect(hwnd, nullptr, FALSE);
        return 0;
    }
    case WM_DESTROY:
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(hwnd, msg, wp, lp);
}

int WINAPI wWinMain(HINSTANCE hInst, HINSTANCE, LPWSTR, int) {
    SetProcessDPIAware();
    int sw = GetSystemMetrics(SM_CXSCREEN), sh = GetSystemMetrics(SM_CYSCREEN);
    (void)sw;
    SCALE = (int)Clamp((sh - 120) / H, 1.2, 2.0);
    CW = (int)(W * SCALE);
    CH = (int)(H * SCALE);

    WNDCLASSEXW wc = {0};
    wc.cbSize = sizeof(wc);
    wc.style = CS_HREDRAW | CS_VREDRAW;
    wc.lpfnWndProc = WndProc;
    wc.hInstance = hInst;
    wc.hCursor = LoadCursor(nullptr, IDC_ARROW);
    wc.hbrBackground = CreateSolidBrush(RGB(6, 4, 18));
    wc.lpszClassName = L"XQMZGame";
    RegisterClassExW(&wc);

    RECT rc = {0, 0, CW, CH};
    DWORD style = (WS_OVERLAPPEDWINDOW & ~WS_MAXIMIZEBOX & ~WS_THICKFRAME);
    AdjustWindowRect(&rc, style, FALSE);
    HWND hwnd = CreateWindowExW(0, L"XQMZGame", L"小球闯迷宫 · 逃脱圆圈迷宫（C++ 版）",
                                style, CW_USEDEFAULT, CW_USEDEFAULT,
                                rc.right - rc.left, rc.bottom - rc.top,
                                nullptr, nullptr, hInst, nullptr);
    if (!hwnd) return 0;

    g_font = CreateFontW(-18, 0, 0, 0, FW_NORMAL, 0, 0, 0, DEFAULT_CHARSET,
                         OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY,
                         DEFAULT_PITCH, L"Microsoft YaHei");
    g_fontB = CreateFontW(-20, 0, 0, 0, FW_BOLD, 0, 0, 0, DEFAULT_CHARSET,
                          OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY,
                          DEFAULT_PITCH, L"Microsoft YaHei");

    ShowWindow(hwnd, SW_SHOW);
    UpdateWindow(hwnd);

    MSG msg;
    while (GetMessageW(&msg, nullptr, 0, 0)) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    return 0;
}
