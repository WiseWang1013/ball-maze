# 小球闯迷宫 · 逃脱圆圈迷宫 —— Java 版（Swing）

Scratch3 作品《小球闯迷宫 4.1》的 Java 重制，放在 `D:\app\小球闯迷宫\java版\`。
一个 jar（**约 18 KB**）+ 一份源码，只用 JDK 自带的 Swing / Java2D，不引第三方库。

![游戏](截图/预览-游戏.png)

---

## 直接玩

双击 **`运行游戏.bat`**，或者命令行：

```bat
java -jar game.jar
```

> jar 用 `--release 8` 编译的，**Java 8 及以上都能跑**（这台机器 PATH 上的就是 JRE 1.8.0_481）。

可选参数：`java -jar game.jar easy`（或 `hard` / `extreme`）直接开局，跳过菜单。
自检：`java -jar game.jar --test`

| 操作 | 键 |
|---|---|
| 移动（8 方向） | `↑ ↓ ← →` 或 `W A S D` |
| 慢走微调 | 按住 `Shift` |
| 暂停 / 继续 | `ESC` |
| 重开本关 | `R` |
| 彩蛋 | `8` 直接通关（原版就有） |

模式：简单 4 圈 / 困难 5 圈 / 极限 5 圈 / 自定义（3–5 圈、1–12 关、初速 0.6–1.4）。

**自动判断脱出**：左下角 `圆环 1/4` 实时更新，已钻出的环变暗，全部钻出后终点变绿并可通关。

---

## 重新编译

需要 **JDK 8+**（这台机器上有 `D:\app\jdk17`，还有 `D:\app\Java\jdk1.8.0_191`）：

```bat
javac -encoding UTF-8 --release 8 -d out Game.java
jar cfe game.jar Game -C out .
```

代码结构（`Game.java`，约 800 行）：

- `World`：纯逻辑（`makeRings` 生成圆环、`hitsRing` 碰撞、脱出计数、过关/掉命）；
- `paintComponent`：Java2D 画圆弧（`Arc2D`，角度同样是数学逆时针）、粒子、HUD；
- 键盘用 **`KeyEventDispatcher` 全局分发**，注册在 `Game` 的**构造函数**里；
  窗口一显示就能收键，不依赖组件焦点（早期版本写在 `main()` 里没真正挂上，表现为「球完全不动」）；
- 高分屏：启动时设 `sun.java2d.dpiaware=true`，否则 150% 缩放会把窗口放大成 1440×1080 跑出屏幕。

---

## 自检

```
java -jar game.jar --test
```

10 项断言，全过（模式数值、4 圈、脱出计数 0→2→4→0、到终点过关、撞环掉命、**按键能让球动**）：

```
PASS 圈数 简单4 / 困难5 / 极限5
PASS 模式数值
PASS 简单是 4 圈
PASS 出生在中心 → 圆环 0/4
PASS 钻出 2 层 → 2/4
PASS 钻出全部 → 4/4 且 escaped
PASS 缩回去 → 计数回落
PASS 到终点过关
PASS 撞圆环掉 1 命
PASS 按上键球会往上走
10 项，10 通过，0 失败
```

---

## 和网页版/ Python 版差别

| | 网页版 | Python 版 | Java 版 |
|---|---|---|---|
| 渲染 | Canvas 发光 | tkinter 平涂 | Swing 抗锯齿线条 |
| 音效 | WebAudio | winsound 蜂鸣 | **无** |
| 皮肤 / 排行榜 | 有 | 有 | **无**（只为机制） |
| 体积 | 55 KB | 42 KB + Python | 18 KB jar |
| 依赖 | 浏览器 | Python 3.8+ | Java 8+ |

机制、数值、圈数、脱出判定、Shift 慢走、`8` 彩蛋全部一致。

---

## 文件

```
game.jar        编译好的程序（java -jar game.jar）
Game.java       源码
运行游戏.bat     双击启动
截图/           预览图
```
