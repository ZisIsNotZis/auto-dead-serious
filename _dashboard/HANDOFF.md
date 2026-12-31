# 恢复本机 Studio

从本仓库根目录启动。先检查用户服务和回环端口，已运行时不要重复启动。迁移时先停旧服务，确认 _local 完整迁入、旧单元不再占用，再运行以下命令。不要把旧线程标识或转交程序带入新服务。

```sh
systemctl --user status vibe-dashboard-18765.service
curl --noproxy '*' -fsS http://127.0.0.1:18765/portfolio >/dev/null
```

临时用户单元已消失且端口空闲时，在新仓库根目录运行：

```sh
systemd-run --user --unit=vibe-dashboard-18765.service --property=Restart=on-failure --property=RestartSec=2s --working-directory="$PWD" "$(command -v python3)" -B "$PWD/_dashboard/server.py"
```

打开[总览](http://127.0.0.1:18765/)和[未完成清单](http://127.0.0.1:18765/#unfinished)。检查项目数、改名仓库的同级文档和一份离线附件。若服务指向旧目录，先核对用户单元的工作目录与启动路径。交接记录随各项目陆续写入，未登记时保留离线入口。旧路径不能用来认定当前工作区。

本机迁移演练使用完全独立的副本和随机回环端口，项目工作区均离线。147 个项目有目标，46 份附件、94 张预览和 2 段视频逐一通过字节或摘要核对。隔离留言重启后可查。实际搬迁后仍要按新路径启动服务并核对新增交接记录。

从 _dashboard 运行 `python3 -B -m unittest -q`。两组内存页面回归为 `node test_ui.cjs` 和 `node test_review_ui.cjs`。浏览器验收需要 playwright-core 和指定的无头专用程序。先核对 test_browser.cjs 中的 headless 设置和程序路径，再执行 `env -u DISPLAY -u WAYLAND_DISPLAY CHROMIUM_PATH="/绝对路径/chrome-headless-shell" node test_browser.cjs`。不自动安装或回退。
