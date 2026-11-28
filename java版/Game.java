// 小球闯迷宫 · 逃脱圆圈迷宫 —— Java (Swing) 版
// 原版：王智涵 的小码王 Scratch3 作品《小球闯迷宫 4.1》
//
// 编译（JDK 8+）：
//   javac -encoding UTF-8 --release 8 -d out Game.java
//   jar cfe game.jar Game -C out .
//   java -jar game.jar
//
// 只依赖 JDK 自带的 Swing / AWT / Java2D。

import java.awt.*;
import java.awt.event.*;
import java.awt.geom.Arc2D;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import javax.swing.*;

public class Game extends JPanel implements ActionListener, MouseListener {

    // ---------------------------------------------------------- 常量
    static final double W = 480.0, H = 360.0;
    static final double RING_CX = 0.0, RING_CY = 9.0;
    static final double GOAL_X = -195.0, GOAL_Y = 129.0, GOAL_BOX = 20.0;
    static final double BALL_R = 5.0;
    static final double BALL_SPEED = 200.0;
    static final double RING_BAND = 9.0;
    static final double RING_MIN_R = 26.0, RING_MAX_R = 162.0;
    static final double TURN_DEG = 7.0;
    static final double TICK_K = 0.35;

    static final Color BG = new Color(6, 4, 18);
    static final Color[] RING_COLORS = {
        new Color(255, 43, 214), new Color(56, 232, 255), new Color(166, 124, 255),
        new Color(255, 212, 94), new Color(77, 255, 158)
    };

    static final String[] MODE_NAME = {"简单", "困难", "极限", "自定义"};
    static final int[] MODE_LEVELS = {6, 32, 1, 3};
    static final int[] MODE_LIVES = {9, 1, 1, 1};
    static final int[] MODE_RINGS = {4, 5, 5, 4};

    static final int M_EASY = 0, M_HARD = 1, M_EXTREME = 2, M_CUSTOM = 3;

    // ---------------------------------------------------------- 数据
    static class Ring {
        double R, gap, gapA, omega;
        int dir;
        Color color;
        boolean out;
    }

    static class Particle {
        double x, y, vx, vy, life, max, r;
        Color color;
    }

    static class World {
        int mode = M_EASY;
        int level = 0, levels = 6, lives = 9;
        double speed0 = 1.0, speed = 1.0, time = 0.0;
        boolean playing = false;
        List<Ring> rings = new ArrayList<Ring>();
        double bx = RING_CX, by = RING_CY;
        List<double[]> trail = new ArrayList<double[]>();
        List<Particle> parts = new ArrayList<Particle>();
        double invuln = 0, deadT = 0, clearT = 0, toastT = 0;
        boolean deathPending = false;
        int escapedN = 0;
        boolean escaped = false;
        int over = 0;
        String toast = "";
        int cusRings = 4, cusLevels = 3;
        double cusSpeed = 1.0;
        Random rnd = new Random();

        int ringCount() { return mode == M_CUSTOM ? cusRings : MODE_RINGS[mode]; }

        double rand(double a, double b) { return a + (b - a) * rnd.nextDouble(); }

        void makeRings() {
            int n = ringCount();
            double minR = n >= 5 ? RING_MIN_R : (n == 4 ? 42.0 : 58.0);
            double step = n <= 1 ? 0 : (RING_MAX_R - minR) / (n - 1);
            rings.clear();
            for (int i = 0; i < n; i++) {
                Ring r = new Ring();
                r.R = Math.floor(minR + step * i + .5);
                int out = n - 1 - i;
                double g = 74 + (RING_MAX_R - r.R) * 0.16 - level * 1.5;
                r.gap = clamp(Math.floor(g + .5), 52, 94);
                r.dir = (out % 2 == 0) ? 1 : -1;
                r.color = RING_COLORS[out % 5];
                double tick = mode == M_EXTREME ? (0.34 + out * 0.05)
                                               : speed * (1 + (i % 3) * 0.12);
                tick = clamp(tick * TICK_K, 0.09, 1.8);
                r.omega = TURN_DEG / tick;
                r.gapA = rand(0, 360);
                r.out = false;
                rings.add(r);
            }
            escapedN = 0;
            escaped = false;
        }

        void resetBall() {
            bx = RING_CX; by = RING_CY;
            trail.clear();
            invuln = 0.9;
        }

        void start(int m) {
            mode = m;
            levels = m == M_CUSTOM ? cusLevels : MODE_LEVELS[m];
            level = 0;
            lives = MODE_LIVES[m];
            speed0 = m == M_CUSTOM ? cusSpeed : 1.0;
            speed = speed0;
            time = 0;
            deadT = 0; clearT = 0; invuln = 0; deathPending = false;
            over = 0; parts.clear(); toastT = 0;
            playing = true;
            makeRings();
            resetBall();
        }

        void restartLevel() {
            deadT = 0; deathPending = false; clearT = 0; invuln = 0;
            speed = speed0;
            makeRings();
            resetBall();
        }

        void burst(double x, double y, int n, Color c) {
            for (int i = 0; i < n; i++) {
                double a = rand(0, Math.PI * 2), sp = rand(40, 190);
                Particle p = new Particle();
                p.x = x; p.y = y;
                p.vx = Math.cos(a) * sp; p.vy = Math.sin(a) * sp;
                p.life = p.max = rand(.35, .8);
                p.color = c; p.r = rand(1.0, 2.6);
                parts.add(p);
            }
        }

        void die() {
            deadT = 0.65; deathPending = true; invuln = 1.0;
            burst(bx, by, 22, new Color(255, 79, 168));
            lives--;
        }

        void levelClear() {
            level++;
            burst(GOAL_X, GOAL_Y, 28, new Color(255, 212, 94));
            if (level >= levels) { playing = false; over = 1; return; }
            clearT = 1.4;
            speed = speed > 0.2 ? speed - 0.1 : 0.2;
            makeRings();
            resetBall();
            toast = "第 " + (level + 1) + " 关 · 圆环加速";
            toastT = 1.6;
        }

        boolean hitsRing(Ring r, double rd) {
            if (Math.abs(rd - r.R) > RING_BAND) return false;
            double ang = Math.toDegrees(Math.atan2(by - RING_CY, bx - RING_CX));
            double tol = Math.toDegrees(Math.asin(clamp((BALL_R + 4.0) / Math.max(1, r.R), 0, 1)));
            return Math.abs(angDiff(ang, r.gapA)) > (r.gap / 2 - tol);
        }

        void update(double dt, boolean left, boolean right, boolean up, boolean down, boolean shift) {
            if (toastT > 0) toastT = Math.max(0, toastT - dt);
            if (clearT > 0) clearT = Math.max(0, clearT - dt);
            for (int i = parts.size() - 1; i >= 0; i--) {
                Particle p = parts.get(i);
                p.x += p.vx * dt; p.y += p.vy * dt; p.life -= dt;
                p.vx *= .98; p.vy *= .98;
                if (p.life <= 0) parts.remove(i);
            }
            if (!playing) return;

            time += dt;
            if (deadT > 0) deadT = Math.max(0, deadT - dt);
            if (invuln > 0) invuln = Math.max(0, invuln - dt);

            if (deathPending && deadT <= 0) {
                deathPending = false;
                if (lives <= 0) { playing = false; over = 2; return; }
                resetBall();
                toast = "命 -1 · 回到中心";
                toastT = 1.6;
            }

            for (Ring r : rings) r.gapA = (r.gapA + r.dir * r.omega * dt + 360.0) % 360.0;

            double ix = 0, iy = 0, spd = BALL_SPEED;
            if (left) ix -= 1;
            if (right) ix += 1;
            if (up) iy += 1;
            if (down) iy -= 1;
            if (shift) spd *= 0.35;
            if (deadT > 0) { ix = 0; iy = 0; }

            double n = Math.hypot(ix, iy);
            if (n > 0) {
                ix /= n; iy /= n;
                bx = clamp(bx + ix * spd * dt, -W / 2 + 6, W / 2 - 6);
                by = clamp(by + iy * spd * dt, -H / 2 + 6, H / 2 - 6);
            }

            trail.add(0, new double[]{bx, by});
            if (trail.size() > 14) trail.remove(trail.size() - 1);

            double rd = Math.hypot(bx - RING_CX, by - RING_CY);
            int nOut = 0;
            for (Ring r : rings) {
                r.out = rd > r.R + RING_BAND;
                if (r.out) nOut++;
            }
            escapedN = nOut;
            boolean allOut = !rings.isEmpty() && nOut == rings.size();
            if (allOut && !escaped) {
                escaped = true;
                toast = "全部圆环已脱出 · 冲向终点！";
                toastT = 1.8;
            } else if (!allOut) {
                escaped = false;
            }

            if (deadT > 0) return;

            if (invuln <= 0) {
                for (Ring r : rings) {
                    if (hitsRing(r, rd)) { die(); return; }
                }
            }

            if (Math.abs(bx - GOAL_X) < GOAL_BOX && Math.abs(by - GOAL_Y) < GOAL_BOX && escaped) {
                levelClear();
            }
        }
    }

    // ---------------------------------------------------------- 界面
    static double clamp(double v, double a, double b) { return v < a ? a : (v > b ? b : v); }

    static double angDiff(double a, double b) {
        double d = (a - b) % 360.0;
        if (d >= 180.0) d -= 360.0;
        if (d < -180.0) d += 360.0;
        return d;
    }

    final World world = new World();
    int ui = 0;                       // 0 title 1 howto 2 mode 3 custom 4 play 5 pause 6 result
    double t = 0;
    boolean kLeft, kRight, kUp, kDown, kShift;
    boolean[][] stars = new boolean[0][];
    double[][] starPos = new double[140][3];
    List<int[]> btns = new ArrayList<int[]>();
    int S = 2, CW = 960, CH = 720;

    public Game() {
        setPreferredSize(new Dimension(CW, CH));
        setBackground(BG);
        setFocusable(true);
        setFocusTraversalKeysEnabled(false);
        addMouseListener(this);
        Random r = new Random(7);
        for (int i = 0; i < 140; i++) {
            starPos[i][0] = r.nextDouble() * CW;
            starPos[i][1] = r.nextDouble() * CH;
            starPos[i][2] = r.nextBoolean() ? 1 : 2;
        }
        new javax.swing.Timer(16, this).start();
        // 键盘全局分发：窗口可见就收键，不依赖组件/窗口焦点细节
        KeyboardFocusManager.getCurrentKeyboardFocusManager().addKeyEventDispatcher(
            new KeyEventDispatcher() {
                public boolean dispatchKeyEvent(KeyEvent e) {
                    if (!isShowing()) return false;
                    if (e.getID() == KeyEvent.KEY_PRESSED) handleKey(e.getKeyCode(), true);
                    else if (e.getID() == KeyEvent.KEY_RELEASED) handleKey(e.getKeyCode(), false);
                    return false;
                }
            });
    }

    int px(double x) { return (int) Math.round((W / 2 + x) * S); }
    int py(double y) { return (int) Math.round((H / 2 - y) * S); }
    int sc(double v) { return (int) Math.round(v * S); }

    void addBtn(int x, int y, int w, int h, int id) { btns.add(new int[]{x, y, w, h, id}); }

    void text(Graphics2D g, int cx, int cy, String s, int size, Color c, boolean bold) {
        g.setFont(new Font("Microsoft YaHei", bold ? Font.BOLD : Font.PLAIN, Math.max(10, size * S / 2)));
        FontMetrics fm = g.getFontMetrics();
        g.setColor(c);
        g.drawString(s, cx - fm.stringWidth(s) / 2, cy + fm.getAscent() / 2 - 2);
    }

    void textLeft(Graphics2D g, int x, int cy, String s, int size, Color c, boolean bold) {
        g.setFont(new Font("Microsoft YaHei", bold ? Font.BOLD : Font.PLAIN, Math.max(10, size * S / 2)));
        FontMetrics fm = g.getFontMetrics();
        g.setColor(c);
        g.drawString(s, x, cy + fm.getAscent() / 2 - 2);
    }

    void textRight(Graphics2D g, int x, int cy, String s, int size, Color c, boolean bold) {
        g.setFont(new Font("Microsoft YaHei", bold ? Font.BOLD : Font.PLAIN, Math.max(10, size * S / 2)));
        FontMetrics fm = g.getFontMetrics();
        g.setColor(c);
        g.drawString(s, x - fm.stringWidth(s), cy + fm.getAscent() / 2 - 2);
    }

    void button(Graphics2D g, int cx, int cy, int w, int h, String label, int id, boolean primary) {
        int x = cx - w / 2, y = cy - h / 2;
        g.setColor(primary ? new Color(255, 63, 208) : new Color(35, 32, 72));
        g.fillRoundRect(x, y, w, h, 12, 12);
        g.setColor(new Color(141, 140, 224));
        g.setStroke(new BasicStroke(2f));
        g.drawRoundRect(x, y, w, h, 12, 12);
        text(g, cx, cy, label, 20, Color.WHITE, true);
        addBtn(x, y, w, h, id);
    }

    void arcRing(Graphics2D g, double R, double gapA, double gap, Color col, float width, boolean dim) {
        int cx = px(RING_CX), cy = py(RING_CY), r = sc(R);
        g.setColor(col);
        g.setStroke(new BasicStroke(width * S, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));
        g.draw(new Arc2D.Double(cx - r, cy - r, 2 * r, 2 * r, gapA + gap / 2, 360 - gap, Arc2D.OPEN));
        if (!dim) {
            g.setColor(new Color(255, 255, 255, 150));
            g.setStroke(new BasicStroke(1.2f));
            g.draw(new Arc2D.Double(cx - r, cy - r, 2 * r, 2 * r, gapA + gap / 2, 360 - gap, Arc2D.OPEN));
        }
    }

    void star(Graphics2D g, int cx, int cy, int rOut, int rIn, Color col, float width) {
        int[] xs = new int[10], ys = new int[10];
        for (int i = 0; i < 10; i++) {
            double a = Math.toRadians(i * 36 - 90);
            double rr = (i % 2 == 0) ? rOut : rIn;
            xs[i] = cx + (int) (Math.cos(a) * rr);
            ys[i] = cy + (int) (Math.sin(a) * rr);
        }
        g.setColor(col);
        g.setStroke(new BasicStroke(width));
        g.drawPolygon(xs, ys, 10);
    }

    void deco(Graphics2D g) {
        for (int i = 0; i < 3; i++) {
            double R = i == 0 ? 58 : (i == 1 ? 110 : 162);
            double a = t * 14 * (i % 2 == 0 ? 1 : -1) + i * 110;
            int cx = px(RING_CX), cy = py(RING_CY), r = sc(R);
            Color c = RING_COLORS[i];
            g.setColor(new Color(c.getRed() / 3, c.getGreen() / 3, c.getBlue() / 3));
            g.setStroke(new BasicStroke(3f));
            g.draw(new Arc2D.Double(cx - r, cy - r, 2 * r, 2 * r, a, 300, Arc2D.OPEN));
        }
    }

    void paintGame(Graphics2D g) {
        for (int i = world.rings.size() - 1; i >= 0; i--) {
            Ring r = world.rings.get(i);
            Color c = r.out ? new Color(r.color.getRed() / 3, r.color.getGreen() / 3,
                                        r.color.getBlue() / 3) : r.color;
            arcRing(g, r.R, r.gapA, r.gap, c, 4f, r.out);
        }
        int gx = px(GOAL_X), gy = py(GOAL_Y);
        boolean on = world.escaped;
        Color gc = on ? new Color(125, 255, 208) : new Color(255, 212, 94);
        star(g, gx, gy, sc(22), sc(9), gc, 3f);
        text(g, gx, gy + sc(34), "终点", 15, gc, true);

        for (Particle p : world.parts) {
            int qx = px(p.x), qy = py(p.y), pr = Math.max(1, sc(p.r));
            float a = (float) clamp(p.life / p.max, 0, 1);
            g.setColor(new Color(p.color.getRed(), p.color.getGreen(), p.color.getBlue(),
                                 (int) (255 * a)));
            g.fillOval(qx - pr, qy - pr, pr * 2, pr * 2);
        }
        for (int i = world.trail.size() - 1; i >= 1; i--) {
            double k = 1 - i / (double) world.trail.size();
            double[] p = world.trail.get(i);
            int qx = px(p[0]), qy = py(p[1]), pr = (int) (BALL_R * S * k * .9);
            if (pr < 1) continue;
            g.setColor(new Color(127, 240, 255, (int) (255 * k * .45)));
            g.fillOval(qx - pr, qy - pr, pr * 2, pr * 2);
        }
        int bx = px(world.bx), by = py(world.by), br = sc(BALL_R);
        g.setColor(new Color(143, 242, 255));
        g.fillOval(bx - br, by - br, br * 2, br * 2);
        g.setColor(Color.WHITE);
        g.setStroke(new BasicStroke(1f));
        g.drawOval(bx - br, by - br, br * 2, br * 2);

        textLeft(g, 20, CH - sc(52), "关卡 " + (world.level + 1) + "/" + world.levels + "  ·  "
                + MODE_NAME[world.mode], 18, new Color(223, 232, 255), true);
        String ringTxt = "圆环 " + world.escapedN + "/" + world.rings.size()
                + (world.escaped ? "   已全部脱出！" : "");
        textLeft(g, 20, CH - sc(31), ringTxt, 16,
                 world.escaped ? new Color(141, 255, 200) : new Color(185, 200, 238), true);
        textLeft(g, 20, CH - sc(10), "方向键/WASD 移动 · Shift 慢走 · ESC 暂停", 13,
                 new Color(127, 141, 176), false);
        if (world.mode == M_EASY) {
            textRight(g, CW - 20, sc(14), world.lives + " 命", 16, new Color(255, 111, 181), true);
        }
        int sec = (int) world.time;
        textRight(g, CW - 20, sc(32), String.format("%02d:%04.1f", sec / 60,
                world.time - (sec / 60) * 60), 16, new Color(191, 244, 255), true);
        if (world.toastT > 0) {
            text(g, CW / 2, (int) (CH * .18), world.toast, 22, Color.WHITE, true);
        }
        if (world.clearT > 0) {
            text(g, CW / 2, (int) (CH * .30), "过了一关！", 28, new Color(200, 255, 224), true);
        }
    }

    @Override
    public void paintComponent(Graphics gg) {
        super.paintComponent(gg);
        Graphics2D g = (Graphics2D) gg;
        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING,
                           RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        g.setColor(BG);
        g.fillRect(0, 0, CW, CH);
        for (int i = 0; i < 140; i++) {
            int x = (int) starPos[i][0], y = (int) starPos[i][1], r = (int) starPos[i][2];
            g.setColor(i % 4 == 0 ? new Color(191, 230, 255) : Color.WHITE);
            g.fillOval(x - r, y - r, r * 2, r * 2);
        }
        btns.clear();
        if (ui <= 3) deco(g);
        switch (ui) {
            case 0: paintTitle(g); break;
            case 1: paintHowto(g); break;
            case 2: paintMode(g); break;
            case 3: paintCustom(g); break;
            case 4: paintGame(g); break;
            case 5: paintPause(g); break;
            case 6: paintResult(g); break;
        }
    }

    void paintTitle(Graphics2D g) {
        text(g, CW / 2, (int) (CH * .16), "S C R A T C H   ·   R E M A K E", 14, new Color(143, 182, 255), false);
        text(g, CW / 2, (int) (CH * .26), "小球闯迷宫", 48, Color.WHITE, true);
        text(g, CW / 2, (int) (CH * .37), "逃脱圆圈迷宫 · 正式版　Java 重制", 18, new Color(143, 163, 200), false);
        button(g, CW / 2, (int) (CH * .55), 300, 84, "开始游戏", 100, true);
        button(g, CW / 2 - 130, (int) (CH * .72), 240, 64, "游戏说明", 101, false);
        button(g, CW / 2 + 130, (int) (CH * .72), 240, 64, "退出", 103, false);
        text(g, CW / 2, (int) (CH * .88), "原版：小码王 Scratch3 作品《小球闯迷宫 4.1》",
             13, new Color(110, 127, 163), false);
    }

    void paintHowto(Graphics2D g) {
        text(g, CW / 2, (int) (CH * .10), "怎么玩", 36, Color.WHITE, true);
        String[] lines = {
            "· 小球困在迷宫中心的旋转圆环里（简单 4 圈、困难/极限 5 圈、自定义 3~5 圈）。",
            "· 方向键 / WASD 八方向移动；按住 Shift 慢走微调。",
            "· 每层环有一个缺口，等缺口转过来钻出去；碰到圆环就死。",
            "· 左下角「圆环 2/5」自动统计脱出了几层，已脱出的环会变暗。",
            "· 全部脱出后终点变绿，跑到左上角终点即过关；每过一关圆环更快。",
            "· ESC 暂停，R 重开本关；按 8 直接通关（原版彩蛋）。",
        };
        for (int i = 0; i < lines.length; i++) {
            text(g, CW / 2, (int) (CH * (.22 + i * .075)), lines[i], 16, new Color(207, 220, 255), false);
        }
        button(g, CW / 2, (int) (CH * .86), 220, 64, "返回", 110, true);
    }

    void paintMode(Graphics2D g) {
        text(g, CW / 2, (int) (CH * .10), "选择模式", 36, Color.WHITE, true);
        text(g, CW / 2, (int) (CH * .18), "（点卡片开始）", 14, new Color(143, 163, 200), false);
        String[] desc = {"6 关 9 命 · 4 圈", "32 关 1 命 · 5 圈", "1 关极速 · 5 圈", "圈数/关卡/初速"};
        int bw = 192, bh = 180;
        for (int i = 0; i < 4; i++) {
            int x = (CW - (4 * bw + 3 * 24)) / 2 + i * (bw + 24);   // 左边界，别按中心算
            int y = (int) (CH * .40) - bh / 2;
            g.setColor(new Color(27, 26, 62));
            g.fillRoundRect(x, y, bw, bh, 14, 14);
            g.setColor(new Color(90, 90, 168));
            g.setStroke(new BasicStroke(2f));
            g.drawRoundRect(x, y, bw, bh, 14, 14);
            text(g, x + bw / 2, y + 46, MODE_NAME[i], 26, Color.WHITE, true);
            text(g, x + bw / 2, y + 112, desc[i], 13, new Color(143, 163, 200), false);
            addBtn(x, y, bw, bh, 120 + i);
        }
        button(g, CW / 2, (int) (CH * .86), 220, 64, "返回", 110, false);
    }

    void paintCustom(Graphics2D g) {
        text(g, CW / 2, (int) (CH * .10), "自定义", 36, Color.WHITE, true);
        String[] nm = {"圈数", "关卡", "初速"};
        for (int i = 0; i < 3; i++) {
            int y = (int) (CH * (.26 + i * .12));
            text(g, CW / 2 - 200, y, nm[i], 20, new Color(223, 232, 255), true);
            String v = i == 0 ? String.valueOf(world.cusRings)
                    : i == 1 ? String.valueOf(world.cusLevels)
                    : String.format("%.2f", world.cusSpeed);
            text(g, CW / 2, y, v, 22, new Color(255, 212, 94), true);
            button(g, CW / 2 + 120, y, 64, 52, "−", 130 + i * 2, false);
            button(g, CW / 2 + 210, y, 64, 52, "＋", 131 + i * 2, false);
        }
        button(g, CW / 2, (int) (CH * .74), 300, 80, "开始游戏", 140, true);
        button(g, CW / 2, (int) (CH * .88), 200, 56, "返回", 110, false);
    }

    void paintPause(Graphics2D g) {
        g.setColor(new Color(10, 8, 32));
        g.fillRoundRect(CW / 2 - 420, CH / 2 - 240, 840, 480, 20, 20);
        g.setColor(new Color(74, 74, 144));
        g.setStroke(new BasicStroke(2f));
        g.drawRoundRect(CW / 2 - 420, CH / 2 - 240, 840, 480, 20, 20);
        text(g, CW / 2, (int) (CH * .32), "已暂停", 40, Color.WHITE, true);
        text(g, CW / 2, (int) (CH * .42), "按 ESC 继续", 16, new Color(143, 163, 200), false);
        button(g, CW / 2 - 260, (int) (CH * .56), 220, 64, "继续", 150, true);
        button(g, CW / 2, (int) (CH * .56), 220, 64, "重开本关", 151, false);
        button(g, CW / 2 + 260, (int) (CH * .56), 220, 64, "主菜单", 152, false);
    }

    void paintResult(Graphics2D g) {
        g.setColor(new Color(6, 4, 26));
        g.fillRect(0, 0, CW, CH);
        boolean win = world.over == 1;
        text(g, CW / 2, (int) (CH * .28), win ? "通 关 !" : "失 败", 56,
             win ? new Color(141, 255, 200) : new Color(255, 123, 156), true);
        int sec = (int) world.time;
        String info = "用时 " + String.format("%02d:%06.3f", sec / 60, world.time - (sec / 60) * 60)
                + "　·　" + MODE_NAME[world.mode] + "　·　"
                + (win ? world.levels : world.level) + " 关";
        text(g, CW / 2, (int) (CH * .44), info, 18, new Color(207, 224, 255), false);
        button(g, CW / 2 - 160, (int) (CH * .62), 260, 76, "再来一局", 160, true);
        button(g, CW / 2 + 150, (int) (CH * .62), 260, 76, "主菜单", 152, false);
    }

    // ---------------------------------------------------------- 交互
    void onButton(int id) {
        switch (id) {
            case 100: ui = 2; break;
            case 101: ui = 1; break;
            case 103: System.exit(0); break;
            case 110: ui = 0; break;
            case 120: world.start(M_EASY); ui = 4; break;
            case 121: world.start(M_HARD); ui = 4; break;
            case 122: world.start(M_EXTREME); ui = 4; break;
            case 123: ui = 3; break;
            case 130: world.cusRings = (int) clamp(world.cusRings - 1, 3, 5); break;
            case 131: world.cusRings = (int) clamp(world.cusRings + 1, 3, 5); break;
            case 132: world.cusLevels = (int) clamp(world.cusLevels - 1, 1, 12); break;
            case 133: world.cusLevels = (int) clamp(world.cusLevels + 1, 1, 12); break;
            case 134: world.cusSpeed = clamp(world.cusSpeed - 0.1, 0.6, 1.4); break;
            case 135: world.cusSpeed = clamp(world.cusSpeed + 0.1, 0.6, 1.4); break;
            case 140: world.start(M_CUSTOM); ui = 4; break;
            case 150: ui = 4; break;
            case 151: world.restartLevel(); ui = 4; break;
            case 152: world.playing = false; ui = 0; break;
            case 160: world.start(world.mode); ui = 4; break;
        }
    }

    public void actionPerformed(ActionEvent e) {
        t += 0.016;
        if (ui == 4) {
            world.update(0.016, kLeft, kRight, kUp, kDown, kShift);
            if (world.over != 0) ui = 6;
        }
        repaint();
    }

    // 由全局键盘分发器调用（不依赖组件焦点）
    public void handleKey(int k, boolean pressed) {
        if (pressed) {
            if (k == KeyEvent.VK_LEFT || k == KeyEvent.VK_A) kLeft = true;
            if (k == KeyEvent.VK_RIGHT || k == KeyEvent.VK_D) kRight = true;
            if (k == KeyEvent.VK_UP || k == KeyEvent.VK_W) kUp = true;
            if (k == KeyEvent.VK_DOWN || k == KeyEvent.VK_S) kDown = true;
            if (k == KeyEvent.VK_SHIFT) kShift = true;
            if (k == KeyEvent.VK_ESCAPE) {
                if (ui == 4) ui = 5;
                else if (ui == 5) ui = 4;
            }
            if (k == KeyEvent.VK_R && (ui == 4 || ui == 5)) {
                world.restartLevel();
                ui = 4;
            }
            if (k == KeyEvent.VK_8 && ui == 4 && world.playing) {
                world.level = world.levels;
                world.playing = false;
                world.over = 1;
                ui = 6;
            }
        } else {
            if (k == KeyEvent.VK_LEFT || k == KeyEvent.VK_A) kLeft = false;
            if (k == KeyEvent.VK_RIGHT || k == KeyEvent.VK_D) kRight = false;
            if (k == KeyEvent.VK_UP || k == KeyEvent.VK_W) kUp = false;
            if (k == KeyEvent.VK_DOWN || k == KeyEvent.VK_S) kDown = false;
            if (k == KeyEvent.VK_SHIFT) kShift = false;
        }
        repaint();
    }

    public void mousePressed(MouseEvent e) {
        int x = e.getX(), y = e.getY();
        requestFocusInWindow();
        for (int i = btns.size() - 1; i >= 0; i--) {
            int[] b = btns.get(i);
            if (x >= b[0] && x < b[0] + b[2] && y >= b[1] && y < b[1] + b[3]) {
                onButton(b[4]);
                break;
            }
        }
        repaint();
    }

    public void mouseReleased(MouseEvent e) {}
    public void mouseClicked(MouseEvent e) {}
    public void mouseEntered(MouseEvent e) {}
    public void mouseExited(MouseEvent e) {}

    // ---------------------------------------------------------- 自检（--test）
    static int pass = 0, fail = 0;

    static void ok(String name, boolean cond) {
        System.out.println((cond ? "PASS " : "FAIL ") + name);
        if (cond) pass++; else fail++;
    }

    static int runTests() throws Exception {
        World w = new World();
        ok("圈数 简单4 / 困难5 / 极限5",
           MODE_RINGS[M_EASY] == 4 && MODE_RINGS[M_HARD] == 5 && MODE_RINGS[M_EXTREME] == 5);
        ok("模式数值", MODE_LEVELS[M_EASY] == 6 && MODE_LIVES[M_EASY] == 9
           && MODE_LEVELS[M_HARD] == 32 && MODE_LEVELS[M_EXTREME] == 1);

        w.start(M_EASY);
        ok("简单是 4 圈", w.rings.size() == 4);
        ok("出生在中心 → 圆环 0/4", w.escapedN == 0 && !w.escaped);
        w.invuln = 0;
        w.by = RING_CY + 100;
        w.update(1 / 60.0, false, false, false, false, false);
        ok("钻出 2 层 → 2/4", w.escapedN == 2 && !w.escaped);
        w.by = RING_CY + 180;
        w.update(1 / 60.0, false, false, false, false, false);
        ok("钻出全部 → 4/4 且 escaped", w.escapedN == 4 && w.escaped);
        w.by = RING_CY + 22;
        w.update(1 / 60.0, false, false, false, false, false);
        ok("缩回去 → 计数回落", w.escapedN == 0 && !w.escaped);

        // 到终点过关（必须先脱出）
        w.start(M_EASY);
        w.invuln = 0;
        w.bx = GOAL_X; w.by = GOAL_Y;
        w.update(1 / 60.0, false, false, false, false, false);
        ok("到终点过关", w.level == 1);

        // 撞环掉命
        w.start(M_EASY);
        w.invuln = 0;
        Ring r0 = w.rings.get(0);
        double a = Math.toRadians(r0.gapA + 180);
        w.bx = RING_CX + Math.cos(a) * r0.R;
        w.by = RING_CY + Math.sin(a) * r0.R;
        w.update(1 / 60.0, false, false, false, false, false);
        ok("撞圆环掉 1 命", w.lives == 8);

        // 按键 → 球真的会动（走 handleKey 这条路径）
        Game g = new Game();
        g.world.start(M_EASY);
        double y0 = g.world.by;
        g.handleKey(KeyEvent.VK_UP, true);
        for (int i = 0; i < 30; i++)
            g.world.update(1 / 60.0, g.kLeft, g.kRight, g.kUp, g.kDown, g.kShift);
        g.handleKey(KeyEvent.VK_UP, false);
        ok("按上键球会往上走", g.world.by > y0 + 10);

        System.out.println("\n" + (pass + fail) + " 项，" + pass + " 通过，" + fail + " 失败");
        return fail == 0 ? 0 : 1;
    }
    public static void main(String[] args) throws Exception {
        if (args.length > 0 && args[0].equals("--test")) System.exit(runTests());
        // 高分屏下按物理像素开窗口，否则 150% 缩放会把 960x720 放大成 1440x1080 跑出屏幕
        System.setProperty("sun.java2d.dpiaware", "true");
        // 可选：java -jar game.jar easy / hard / extreme 直接开局
        final int startMode = args.length > 0
                ? (args[0].equalsIgnoreCase("hard") ? M_HARD
                   : args[0].equalsIgnoreCase("extreme") ? M_EXTREME : M_EASY)
                : -1;
        SwingUtilities.invokeLater(new Runnable() {
            public void run() {
                Game panel = new Game();
                int sh = Toolkit.getDefaultToolkit().getScreenSize().height;
                panel.S = (int) clamp((sh - 120) / H, 1.2, 2.0);
                panel.CW = (int) (W * panel.S);
                panel.CH = (int) (H * panel.S);
                panel.setPreferredSize(new Dimension(panel.CW, panel.CH));
                for (int i = 0; i < 140; i++) {
                    panel.starPos[i][0] = Math.random() * panel.CW;
                    panel.starPos[i][1] = Math.random() * panel.CH;
                }
                JFrame f = new JFrame("小球闯迷宫 · 逃脱圆圈迷宫（Java 版）");
                f.setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
                f.setResizable(false);
                f.add(panel);
                f.pack();
                f.setLocationRelativeTo(null);
                f.setVisible(true);
                if (startMode >= 0) { panel.world.start(startMode); panel.ui = 4; }
                panel.requestFocusInWindow();
            }
        });
    }
}
