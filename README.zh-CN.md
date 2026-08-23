# RecEasy

> 像截图一样录屏：框选矩形或手绘不规则区域，只录真正需要的内容。

简体中文 | [English](README.md)

RecEasy 是一个轻量的 Windows 托盘录屏工具，同时面向普通用户和 AI 智能体。用户可以通过全局快捷键或托盘菜单录屏，智能体则可以通过 CLI、MCP 和项目附带的 Skill 操作同一套能力。

<p align="center">
  <img src="docs/assets/receasy-demo-v3.gif" alt="RecEasy recording workflow demo" width="760">
</p>
<p align="center"><sub>演示使用英文界面；可在设置中即时切换为简体中文。</sub></p>

## 主要特性

- 支持全屏、矩形和手绘不规则区域录屏
- 支持视觉目标追踪、置信度状态和目标丢失提示
- 默认录制系统声音，可选混入麦克风
- 可选录制系统鼠标指针，指针样式与系统一致
- 可拖动的六分区圆形控制盘，并保留完整托盘菜单
- 录制边框持续可见且可以拖动，同时从最终视频中排除
- 自动将界面逻辑坐标转换为物理像素，适配 Windows DPI 缩放
- 可切换简体中文 / English 界面，并可配置全局快捷键、保存目录和 15–60 FPS
- 录制后可以重命名、打开目录或安全移入回收站
- FFmpeg 完全在后台编码，不弹出命令窗口
- 提供 JSON CLI、MCP Server 和可复用智能体 Skill

## 使用流程

RecEasy 常驻系统托盘，并提供可以拖动的六分区圆形控制盘：**全屏、矩形、自由、追踪、停止和设置**。按住中心圆可以移动；点击右上角 × 可以隐藏，再通过托盘的“显示圆盘”恢复。

### 圆形控制盘

<p align="center">
  <img src="docs/assets/radial-controller.svg" alt="RecEasy 六分区圆形录屏控制盘" width="320">
</p>

| 分区 | 功能 |
| --- | --- |
| 全屏 | 点击后立即录制主显示器 |
| 矩形 | 拖动选择矩形录制区域 |
| 自由 | 手绘不规则录制边界 |
| 追踪 | 框选视觉目标并跟随其移动 |
| 停止 | 结束录制并完成视频写入 |
| 设置 | 配置快捷键、保存目录和帧率 |

中心圆会显示录制时长，同时也是圆盘的拖动手柄。右上角小 × 只隐藏圆盘，不会退出 RecEasy。

1. 从圆盘、托盘、CLI 或 MCP 选择录制模式。
2. 全屏模式直接开始；矩形、自由和追踪模式由用户绘制区域，`Esc` 可以取消。
3. RecEasy 会先完成 FFmpeg 和屏幕采集准备，红色边框出现时才代表真正开始录制。
4. 录制边框可以拖动；追踪模式会跟随紧贴框选的视觉目标，目标丢失时边框变黄。
5. 使用停止快捷键、圆盘、托盘、CLI 或 MCP 结束录制。
6. 完成后可以重命名、保留时间名称，或者将不满意的视频移入回收站。

默认快捷键：

| 操作 | 快捷键 |
| --- | --- |
| 矩形区域录屏 | `Ctrl+Shift+1` |
| 自由区域录屏 | `Ctrl+Shift+2` |
| 停止录制 | `Ctrl+Shift+0` |
| 取消选区 | `Esc` |

## 环境要求

- Windows 10 或 Windows 11
- Python 3.11 或更高版本
- [FFmpeg](https://ffmpeg.org/) 已加入 `PATH`

## 安装

克隆项目并以可编辑模式安装：

```powershell
git clone https://github.com/XiuxianCoder/RecEasy.git
cd RecEasy
uv sync --extra mcp --extra dev
```

确认 FFmpeg 可用：

```powershell
ffmpeg -version
```

启动桌面端：

```powershell
uv run receasy
```

启动后 RecEasy 会常驻系统托盘。

## 设置与数据目录

通过 **RecEasy 托盘图标 → 设置** 可以修改：

- 界面语言：简体中文或 English
- 矩形录屏快捷键
- 自由区域录屏快捷键
- 停止录制快捷键
- 录屏文件保存目录
- 15、24、30 或 60 FPS
- 系统声音与麦克风录制
- 是否在录屏中显示鼠标指针
- 是否显示托盘通知

Windows 默认目录：

```text
录屏文件：%LOCALAPPDATA%\RecEasy\recordings
配置文件：%LOCALAPPDATA%\RecEasy\config.json
```

第一次录制时会自动创建保存目录。

## 命令行接口

CLI 通过本地控制服务连接桌面端，因此使用命令前需要先运行 `receasy`。如果没有激活虚拟环境，请在命令前加 `uv run`。

```powershell
# 查询状态
receasy-cli status

# 打开选区，选定后开始录制
receasy-cli select fullscreen
receasy-cli select rectangle
receasy-cli select freeform
receasy-cli select tracking

# 停止并完成 MP4 文件写入
receasy-cli stop
receasy-cli tracking off
receasy-cli tracking on
receasy-cli discard-last

# 设置
receasy-cli show-settings
receasy-cli show-toolbar
receasy-cli hide-toolbar
receasy-cli open-output-directory
receasy-cli rename-last "产品演示"
receasy-cli get-settings
receasy-cli set-setting rectangle_hotkey "Ctrl+Alt+R"
receasy-cli set-setting freeform_hotkey "Ctrl+Alt+F"
receasy-cli set-setting stop_hotkey "Ctrl+Alt+S"
receasy-cli set-setting output_dir "D:\Recordings"
receasy-cli set-setting fps 60
receasy-cli set-setting language en
receasy-cli set-setting record_system_audio true
receasy-cli set-setting record_microphone true
receasy-cli set-setting record_cursor true
receasy-cli set-setting notifications_enabled false
```

命令返回 JSON，方便脚本解析，也方便智能体稳定调用。

## MCP 服务

通过 stdio 启动 MCP Server：

```powershell
receasy-mcp
```

MCP 客户端配置示例：

```json
{
  "mcpServers": {
    "receasy": {
      "command": "receasy-mcp"
    }
  }
}
```

如果 MCP 客户端找不到该命令，请填写可执行文件的完整路径，或者使用安装 RecEasy 时的同一个 Python 环境运行模块。

### MCP 工具列表

| 工具 | 用途 |
| --- | --- |
| `get_recorder_status` | 查询选区、录制状态和最近输出路径 |
| `select_recording_region` | 打开矩形或自由区域选区 |
| `stop_recording` | 停止录制并完成文件写入 |
| `open_recording_directory` | 打开当前录屏保存目录 |
| `rename_last_recording` | 重命名最近完成的 MP4 |
| `show_recorder_settings` | 打开图形化设置窗口 |
| `get_recorder_settings` | 读取快捷键、保存目录和帧率 |
| `update_recorder_settings` | 修改一个或多个设置项 |

选区仍由用户交互完成：智能体决定发起哪种选区，用户决定哪些屏幕内容可以被录制。

## 智能体 Skill

项目附带的 Skill 位于 [`skills/receasy/SKILL.md`](skills/receasy/SKILL.md)，主要约束智能体：

- 开始前先查询当前录制状态；
- 避免创建相互冲突的录制任务；
- 由用户亲自圈定可能包含敏感信息的屏幕区域；
- 停止后确认最终文件路径；
- 优先使用 MCP，不可用时再回退到 CLI。

可以将 `skills/receasy` 目录复制或链接到智能体平台支持的 Skill 目录中。

## 架构

```text
托盘 / 快捷键 ─┐
CLI ───────────┼─> 本地控制服务 ─> 模式 / DPI 映射 ─> 屏幕采集 / 追踪 ─> FFmpeg ─> MP4
MCP / Skill ───┘
```

托盘、CLI 和 MCP 共用同一个录制核心，保证人工操作和智能体操作具有一致的行为。

## 当前限制

- 默认录制系统声音；麦克风可在设置页、CLI 或 MCP 中按需开启，双音轨会自动混音进 MP4。
- 追踪模式会先从选择框中提取前景主体，使用 CSRT 连续追踪；目标短暂丢失时会在整个桌面范围重新搜索。
- 目标外观越鲜明、在屏幕中保留的部分越多，重新捕获越稳定。
- 标准 MP4 使用矩形画布；不规则录屏会使用手绘区域的包围盒，并遮盖形状外的像素。
- 鼠标指针录制默认关闭，可在设置页或 CLI/MCP 中开启；录制的是系统当前指针样式，指针移出选区时不会出现在画面中。
- 已自动适配单显示器和单屏内的 DPI；跨越不同 DPI 显示器的选区仍需要更多真机测试。
- 同一时间只能存在一个选区或录制任务。

## 开发路线

- 暂停和继续
- 鼠标点击效果高亮
- 支持透明背景的不规则 WebM
- Windows 安装包和开机启动
- 多显示器与混合 DPI 自动化测试

## 参与贡献

欢迎提交 Issue、错误报告、文档改进和 Pull Request。反馈录屏问题时，建议附上 Windows 版本、显示器布局、DPI 缩放、选区模式和相关日志，但请不要上传包含敏感屏幕内容的素材。

## 许可证

RecEasy 使用 [MIT 许可证](LICENSE) 开源。

---

如果 RecEasy 帮你少点了几次鼠标，或者让你的智能体长出了“一双会录屏的手”，欢迎赏一颗 ⭐。Star 很小，但足以让开源作者开心得多写两个功能。
