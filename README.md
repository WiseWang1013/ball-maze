# 小球闯迷宫 · 逃脱圆圈迷宫 —— C++ 版（Win32 / GDI）

Scratch3 作品《小球闯迷宫 4.1》的 C++ 重制，放在 `D:\app\小球闯迷宫\cpp版\`。
单文件源码 + 一个 exe，**不依赖任何运行库**（静态链接 CRT），拷走 `game.exe` 就能玩。

![标题](截图/预览-标题.png)
![游戏](截图/预览-游戏.png)

---

## 直接玩

双击 **`game.exe`**。约 **178 KB**，只用了 `user32` / `gdi32`。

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

需要 **Visual Studio 的 C++ 工具链**（这台机器上装在 `D:\app\Microsoft Visual Studio\18\Community`，
带 MSVC 14.51 和 Windows SDK 10.0.26100）。

```bat
call "D:\app\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat"
cl /nologo /EHsc /O2 /utf-8 /MT main.cpp /Fe:game.exe /link /SUBSYSTEM:WINDOWS user32.lib gdi32.lib
```

`/MT` 是静态 CRT（exe 大一点，但不挑机器）。也可以直接双击 `build.bat`。

代码结构（`main.cpp`，约 900 行）：

- `World`：纯逻辑（圆环生成 `MakeRings`、碰撞 `HitsRing`、脱出计数、过关/掉命）；
- `Render`：每帧画到内存 DC 再 `BitBlt`（双缓冲，不闪）；
- `AngleArc` 画圆弧 —— 它的角度就是「数学逆时针、y 向上」，和判定用的角度同一套；
- 按钮是每帧重建的矩形列表，`WM_LBUTTONDOWN` 里命中测试。

---

## 和网页版/ Python 版差别

| | 网页版 | Python 版 | C++ 版 |
|---|---|---|---|
| 渲染 | Canvas 发光 | tkinter 平涂 | GDI 平涂（圆弧 + 抗锯齿字体） |
| 音效 | WebAudio | winsound 蜂鸣 | **无** |
| 皮肤 / 排行榜 | 有 | 有 | **无**（只为机制） |
| 体积 | 55 KB 单文件 | 42 KB + Python | 178 KB exe |
| 依赖 | 浏览器 | Python 3.8+ | 无 |

机制、数值、圈数、脱出判定、Shift 慢走、`8` 彩蛋全部一致。

---

## 文件

```
game.exe     编译好的程序（双击即玩）
main.cpp     源码
build.bat    一键重新编译
截图/        预览图
```
