# 电感式编码器板载线圈生成器 (Inductive Encoder Coil Generator)

[![KiCad 11](https://img.shields.io/badge/KiCad-11.0%20IPC%20API-blue.svg)](https://www.kicad.org)
[![Language](https://img.shields.io/badge/语言-中英文自动切换-green.svg)]()

一个用于 KiCad 11 的 IPC API 插件，用于生成电感式编码器的正弦/余弦差分感应线圈。支持贝塞尔曲线平滑、自动过孔放置和分层防交叉。

A KiCad 11 IPC API plugin for generating sin/cos differential coils for inductive encoders. Supports Bezier curve smoothing, automatic via placement, and layer-staggered routing.

> **版本说明 / Version note**
> 主分支 (`master`) 已迁移到 KiCad 11 的 IPC API (`kipy`)，不再依赖旧版 SWIG `pcbnew`。
> KiCad 9/10 的旧版实现保存在备份分支 `backup/kicad10-swig`。
> `master` now targets the KiCad 11 IPC API (`kipy`) and no longer uses the legacy SWIG `pcbnew` API.
> The legacy implementation is preserved on branch `backup/kicad10-swig`.

## 概述 / Overview

本插件可在 KiCad PCB 编辑器中快速生成用于电感式编码器的正弦（SIN）和余弦（COS）差分线圈。线圈采用正余弦波形调制，过孔自动放置在波峰/波谷处并切换层，确保同层走线永不交叉短路。生成后的线圈自动按网络分组，便于后续编辑。

This plugin quickly generates sine (SIN) and cosine (COS) differential coils for inductive encoders in KiCad PCB Editor. The coils are modulated with sine/cosine waveforms; vias are automatically placed at peaks/valleys and switch layers, ensuring that traces on the same layer never cross or short. Generated coils are automatically grouped by net for easy later editing.

## 功能特性 / Features

- **KiCad 11 IPC API** – 通过 `kipy` 与运行中的 PCB 编辑器通信，兼容 KiCad 11 移除 SWIG 外部插件后的架构
- **正余弦线圈** – 生成符合正弦/余弦函数的差分感应线圈
- **贝塞尔曲线支持** – 可选使用三次贝塞尔曲线获得更平滑的走线
- **自动过孔与换层** – 在波峰/波谷处自动添加过孔并切换层（F.Cu ↔ B.Cu）
- **分层防交叉** – 同层走线永不交叉，避免短路
- **自动分组** – 生成的线圈按网络（COIL_SIN、COIL_COS）自动分组
- **单次撤销** – 整个生成过程作为一次提交，可一键撤销
- **多语言界面** – 根据系统语言自动切换中文/英文界面
- **非模态窗口** – 参数设置窗口不锁死主界面，可同时操作 PCB

## 安装指南 / Installation

> **PCM 安装包 / PCM package**：可直接下载 `inductive-encoder-coil-1.1.0-pcm.zip`，在 KiCad 11 中打开 **插件与内容管理器（PCM）→ 从文件安装（Install from file）** 选择该压缩包完成安装。
> Download `inductive-encoder-coil-1.1.0-pcm.zip` and use **Plugin and Content Manager → Install from file** in KiCad 11.

也可以手动安装 / Or install manually:

1. 将本插件文件夹（`inductive_encoder_coil`）复制到 KiCad 11 的第三方插件目录：
   - **Windows**: `%APPDATA%\kicad\11.0\3rdparty\plugins\`
   - **Linux/macOS**: `~/.local/share/kicad/11.0/3rdparty/plugins/`

2. 确认 KiCad 11 已启用 IPC API：**偏好设置 → 插件 → 启用 KiCad API**（`kicad_common.json` 中 `api.enable_server: true`）。

3. 启动 KiCad 11。首次运行时 KiCad 会为插件创建独立虚拟环境，并按 `requirements.txt` 自动安装 `wxPython`、`protobuf`、`pynng`、`zstandard`。`kipy` 由 KiCad 11 自带，**不要**安装 PyPI 上的 `kicad-python`。

4. 打开 PCB 编辑器，点击工具栏按钮 **电感编码器线圈**（**Inductive Encoder Coil**）启动插件。

> 若自动安装依赖失败，可在插件目录下手动执行：
> `"<KiCad>\bin\python.exe" -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt`

## 使用方法 / Usage

1. 打开一个 PCB 文件。
2. 点击工具栏按钮 **电感编码器线圈**（或 **Inductive Encoder Coil**）。
3. 在参数设置窗口中调整各项参数（见下文）。
4. 点击 **生成线圈**（**Generate**）按钮，线圈将通过 IPC 直接写入当前 PCB。
5. 生成的线圈已按网络分组，可在 PCB 中移动、旋转或进一步编辑；如不满意可按 `Ctrl+Z` 一次撤销全部生成结果。

## 参数说明 / Parameters

| 参数 | 英文 | 默认值 | 说明 |
|------|------|--------|------|
| 中心半径 (mm) | Mid Radius | 10.0 | 线圈的平均半径 |
| 波形幅度 (mm) | Amplitude | 1.2 | 正弦波的幅度（径向调制量） |
| 极对数 | Pole Pairs | 8 | 正弦波周期的对数（决定线圈的极数） |
| 走线宽度 (mm) | Track Width | 0.2 | 线圈走线的宽度 |
| 过孔外径 (mm) | Via Outer | 0.6 | 过孔的外径（焊盘直径） |
| 过孔孔径 (mm) | Via Drill | 0.3 | 过孔的钻孔直径 |
| 单段平滑点数 | Smooth Segments | 48 | 每段（半周期）使用的直线段点数（仅当不使用贝塞尔曲线时生效） |
| 使用贝塞尔曲线 | Use Bezier Curve | 否 | 启用后使用三次贝塞尔曲线绘制，走线更平滑 |

## 文件结构 / Files

| 文件 | 说明 |
|------|------|
| `plugin.json` | KiCad 11 插件清单（IPC action plugin） |
| `inductive_encoder_action.py` | 入口点：`main()`、依赖检查、热重载、IPC 会话 |
| `EncoderSinCosCoil.py` | 线圈几何计算与 `kipy` 图元构建（Track / BoardBezier / Via / Group） |
| `gui.py` | wxPython 参数设置窗口与波形预览 |
| `kipy_bootstrap.py` | 检测已加载的缺陷版 `kicad-python` |
| `requirements.txt` | 插件虚拟环境依赖（含国内镜像） |
| `icons/` | 24px / 48px 明、暗主题工具栏图标 |

## 截图 / Screenshots

![插件界面](https://github.com/user-attachments/assets/88eea0ed-3479-432a-944a-e25aa7472907)

![生成的线圈示例](https://github.com/user-attachments/assets/a0683b23-c61b-4c22-845a-2df604c6795e)

## 贡献 / Contributing

欢迎提交 Issue 或 Pull Request 来改进本插件。

1. Fork 本仓库。
2. 创建功能分支：`git checkout -b feature/your-feature`
3. 提交更改：`git commit -am 'Add some feature'`
4. 推送到分支：`git push origin feature/your-feature`
5. 提交 Pull Request。

## 许可证 / License

本项目按原样提供，详情请参阅仓库的许可证声明。

## 致谢 / Acknowledgments

- 感谢 KiCad 团队提供的强大 PCB 设计平台及 IPC API。
- 感谢所有测试者和贡献者的反馈。

---

**提示**：如果插件未出现在工具栏，请确认 KiCad 11 已扫描插件，且 `api.enable_server` 为 `true`；同时只运行一个 KiCad 实例。

**Tip**: If the plugin does not appear in the toolbar, ensure KiCad 11 has rescanned plugins, `api.enable_server` is `true`, and only one KiCad instance is running.
