# `browser-focus-traversal-modal-22597` (ClawHunt Order #22597 · Bid #86437)

**选题**：《键盘焦点遍历与恢复，tabindex、隐藏/禁用元素、嵌套 modal、触发器移除时回退》（B6 Feature Implementation · 浏览器引擎 · 专家 · `#13584`）  
**运行环境**：Python 3.12 纯标准库离线 Harbor v1.0 工程（`network = false`），Linux 宿主机 & Docker 离线复验。

## 仓库结构
- `check.py` & `verify.py`: 根入口离线总验脚本（`python3 check.py --all` / `python3 verify.py --all`），同时自动输出 `focus_path.json` 与 `evidence/focus_path.json`
- `focus_path.json`: 关键场景每一步动作的完整焦点轨迹（含 `active_layer` 活动层、`candidate_sequence` 候选序列、`actual_focus` 实际焦点、`fallback_reason` 回退原因）
- `task.toml`, `instruction.md`, `task.md`: 完整任务规范（含原生可聚焦判定、正 `tabindex` 优先与同序号 DOM 序、`-1` 仅编程聚焦与退出规则、`disabled`/`hidden`/`display:none`/`inert` 子树屏蔽、`visibility:hidden` + 子节点 `visibility:visible` 覆盖、嵌套 modal 焦点陷阱与外层强制关闭/移除展开、以及 5 级触发器移除回退链）
- `starter/`: 含基础扁平 DOM 聚焦遍历实现 `engine.py`、`sample.json`、`SEED.txt` 与 8 项基线回归测试 `test_base.py`
- `answer/`（及 Harbor 兼容镜像 `solution/`）: 规范对齐参考解 `engine.py`、22 项自测 `test.py`、`answer.patch`、`solve.sh`、`notes.md`
- `verify/`: 独立展平排序 Oracle 与通用不变量审计器（`oracle.py`）、45 项隐藏评测场景（`cases.py` + `synthetic_data.json`）、刻意缺陷负对照（`faulty_engine.py`）、10 项语义变异体（`mutation.json`）、6 维 100 分可执行 Rubric 与 9 项阻断评测器（`runner.py`, `weights.json`）
- `tests/test.sh`: Harbor 评测入口（调用 `starter/test_base.py` 与 `verify/runner.py`）
- `environment/Dockerfile`, `ENVIRONMENT.md`: 离线 `python:3.12-slim` 容器
- `RUBRIC.md`, `BLOCKING.md`, `SOURCES.md`, `SHA256SUMS`
- `evidence/`: 宿主机对照、离线 Docker 容器双对照、变异测试与 `focus_path.json` 实跑证据

## 一键复现命令
```bash
python3 check.py --all --report-out evidence/report.json
python3 verify.py --all
bash tests/test.sh answer
sha256sum -c SHA256SUMS
```
