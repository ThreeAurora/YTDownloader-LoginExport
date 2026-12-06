# 相对上游的改动清单（UPSTREAM_CHANGES）

[English](./UPSTREAM_CHANGES.en-US.md) | 中文

- **基线**：[aandrew-me/ytDownloader](https://github.com/aandrew-me/ytDownloader) 上游 main **6432bbe**（2026-12-06 同步；package.json version=**4.2.1**，即 v4.2.0 正式版之后再跟 10 个修复/功能提交）。从 v4.0.2（872210d）到本基线共 54 个上游提交。
- **运行时**：Electron **44.6.0**，取自官方 **v4.2.0** Windows 包（`YTDownloader.exe` 文件版本显示 4.2.0）；应用代码为 4.2.1。两者版本号不一致属预期，自动更新已关闭。
- **上游形态**：v4 起为单页应用（页面并入 `html/index.html`，`preload.js` contextIsolation 桥接 + playwright 测试）。本仓库跟踪的 `resources/app/` 即安装目录形态（Electron 运行时在仓库根，不入库）。
- **改动时间**：v3.22.0 魔改=2026-08-19（DSH 会话）；v4 升级与魔改重移植=2026-09-02；v4.2.1 同步=2026-12-06。

## 一、应用内 YouTube 登录导出 cookies（核心魔改）

| 文件 | 改动 | 目的 |
| --- | --- | --- |
| `resources/app/main.js` | 新增 `open-youtube-login` IPC handler、`openLoginWindowAndWait()`、`exportLoginCookies()`；`appState` 增加 `loginWindow`/`loginWaiters` | 设置页「登录」按钮打开内置登录窗口（`persist:ytdlp-login` 独立分区，Google 登录 → YouTube），检测到 `SID/__Secure-3PSID/__Secure-3PAPISID/SAPISID/LOGIN_INFO` 等登录态后延迟 1.5s 自动关窗 |
| `resources/app/main.js` | 导出 Netscape 格式文本随 invoke 结果返回渲染层；同步写 `<用户目录>\.ytDownloader\cookies.txt`（旧版魔改约定路径） | 与上游原生 cookies 机制对接，并兼容应用外的 `yt-dlp.conf --cookies` 用法 |
| `resources/app/html/index.html` | cookies 区新增「登录 YouTube 自动导入 Cookies」按钮 + 状态行；**移除 Browser 来源选项** | 上游已内置「Netscape cookie 块 → userData/cookies.txt」同步机制，登录导出直接喂进该机制；`--cookies-from-browser` 在新版 Edge/Chrome（DPAPI/App-Bound 加密）下报 `Failed to decrypt with DPAPI`（yt-dlp issue #10927），整条路径移除 |
| `resources/app/src/preferences.js` | 登录按钮事件：invoke 主进程登录 → 按生成标记替换旧登录块（手动粘贴的块不动）→ `saveAndSyncCookieBlocks` 原生落盘；历史 `cookieSource=browser` 强制回退 `file` | 下载参数链路（`resources/app/src/renderer.js` / `resources/app/src/playlist.js`）原生读取 cookies.txt，无需改动 |
| 仓库外 | `<用户目录>\.ytDownloader\cookies.txt` + `yt-dlp.conf`（`--cookies`） | 兼容直接调用 yt-dlp 的场景（不入库） |

> 上游 4.2.1 仍未实现应用内登录导出；官方只有「浏览器 cookies / 手填 Netscape 块」两条路。

## 二、音频格式优选

| 文件 | 改动 | 目的 |
| --- | --- | --- |
| `resources/app/src/renderer.js` | ①不再在紧凑模式下隐藏 webm(opus) 音频条目；②无显式音频偏好时默认 `standaloneAudioPref="opus"`（显式选择仍优先） | 上游 4.2.1 仍用评分制选优（bitrate 权重≈体积优先、语言优先级保留），魔改只补「默认 opus + opus 条目不隐藏」两点，其余沿用上游引擎 |

## 三、修复「打开文件」只定位不打开

| 文件 | 改动 | 目的 |
| --- | --- | --- |
| `resources/app/main.js` | 新增 `openFileWithFallback()`；`show-file` 的 `ipcMain.on` / `ipcMain.handle` 两处由 `shell.showItemInFolder`（定位）改为 `shell.openPath`（真打开），失败时回退定位 | 修复上游命名与实现不一致的 bug |

- **上游问题（4.2.1 仍在）**：`show-file` 通道被复用在历史记录「打开」、下载完成「打开」、压缩完成「点击以打开」、桌面通知点击；按钮文案为「打开」/「Open」，实现却是 `shell.showItemInFolder()`——只打开文件管理器并选中文件，不打开文件本身。
- **修复语义**：`shell.openPath(path)` 成功返回空字符串、失败返回错误描述；失败时退回 `showItemInFolder`，保证「至少能找到文件位置」。
- **牵连说明**：此前该缺陷造成「用系统文件管理器还是第三方文件管理器打开」的表现差异被误判为目录管理器接管所致，实为本处 API 用错。

## 四、JS 运行时优先使用内置 node.exe（2026-12-06 新增）

| 文件 | 改动 | 目的 |
| --- | --- | --- |
| `resources/app/src/utils.js` | `getJsRuntimePath()` 在 Electron `execPath` 之前增加「随包 `node.exe` 优先」分支（非 Windows Store 环境）；Electron 复用降为后备 | 上游 4.2.1 改为把 Electron 自己当 Node 运行时（`ELECTRON_RUN_AS_NODE=1`），但 yt-dlp 的 EJS 挑战求解在 Electron 44 / Node 24 下失败，报 `Requested format is not available`；换内置 Node 22.23.5 正常 |

- 上游 4.2.1 的打包清单已移除 `node*`，本仓仍保留 `resources/app/node.exe`（约 87 MB），否则应用内无法下载 YouTube。
- 该分支是同步 4.2.1 时必须重放的补丁，不能漏。

## 五、魔改标识与维护策略

| 文件 | 改动 | 目的 |
| --- | --- | --- |
| `resources/app/html/mod_notes.html` | 应用内「魔改说明」页；其依赖 `resources/app/assets/css/extra.css`（上游 v4 已删）随仓保留 | 魔改内容在软件内可见 |
| `resources/app/html/index.html` + `resources/app/src/common.js` | 侧栏新增「魔改说明」导航按钮（无 `data-target`，不参与视图切换），点击经 `load-page` 打开独立副窗 | 入口 |
| `resources/app/main.js` | 主/副窗口标题固定「YTDownloader魔改by简单」，拦截 `page-title-updated` | 魔改标识 |
| `resources/app/main.js` | `triggerUpdateCheck()` 开头直接 return（自动更新整体关闭，含手动检查入口） | 防止上游版本覆盖魔改 |

## 六、运行时附带（非魔改）

- `ffmpeg/`、`node.exe`、`node_modules/`（yt-dlp-wrap-plus 2.5.0 等）为安装目录运行时本体，随防丢仓入库。
- 上游 4.2.1 已删除根级 `patch-snap.js` 与 `postinstall` 钩子，本仓不再保留该文件。

## 七、同步记录

- **v4 升级**（2026-09-02）：从 v3.22.0 升到 4.0.2（872210d），三项魔改重移植。
- **打开文件修复**（2026-09-18）：`main.js` 的 `show-file` 语义纠偏。
- **v4.2.1 同步**（2026-12-06）：运行时换官方 v4.2.0 的 Electron 44.6.0；应用代码取 upstream/main 6432bbe（4.2.1，54 个提交）；重放全部魔改；新增「内置 node.exe 优先」补丁；yt-dlp 升到 2026.12.06，修复 `The page needs to be reloaded`。
