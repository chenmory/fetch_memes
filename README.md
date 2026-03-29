# fetchMemeImage

从互联网批量获取梗图（meme）链接，并可选下载到本地。支持 **英文社区梗图**（Reddit 等）与 **中文语境**（B 站搜索封面）。纯 Python 标准库，无需额外依赖。

**English:** Small CLI tools to fetch meme image URLs and optionally save them. Sources: [meme-api.com](https://meme-api.com) (Reddit) and Bilibili search (Chinese thumbnails). Uses only the Python standard library.

---

## 功能概览

| 方式 | 脚本 / 参数 | 数据来源 | 默认下载目录 |
|------|----------------|----------|----------------|
| 英文梗图 | `fetch_memes.py`（默认 `--source reddit`） | meme-api.com 聚合的 Reddit 版块 | `./memes` |
| 中文梗图 | `fetch_memes.py --source cn` 或 `fetch_memes_cn.py` | B 站公开搜索（视频封面 + 中文标题） | `./memes_cn` |

说明：中文模式拿到的是 **视频封面图**，与正片画面可能不完全一致；英文模式会标注 `NSFW` 字段，请自行判断是否适合你的场景。

---

## 环境要求

- **Python 3.9+**（推荐 3.10+）
- 无需 `pip install`，仅使用标准库

---

## 快速开始

```bash
git clone https://github.com/chenmory/fetch_memes.git
cd fetch_memes
```

### 英文梗图（默认）

```bash
# 只打印链接，默认 6 条，大众向版块
python fetch_memes.py

# 下载到 ./memes
python fetch_memes.py --count 10 --download

# 程序员向版块
python fetch_memes.py --preset programmer --count 8 --download

# 自定义 Reddit 版块（用 + 连接）
python fetch_memes.py --subreddits wholesomememes+memes --count 8 --download

# 输出 JSON
python fetch_memes.py --count 5 --json
```

### 中文梗图

```bash
# 统一入口（下载默认写入 memes_cn）
python fetch_memes.py --source cn --count 8 --download

# 或单独运行中文脚本
python fetch_memes_cn.py --count 8 --download
```

### 常用参数

| 参数 | 说明 |
|------|------|
| `--count N` | 获取条数（上限 50） |
| `--download` | 下载图片到 `--out` 指定目录 |
| `--out PATH` | 输出目录；未指定时，`reddit` 默认 `./memes`，`cn` 默认 `./memes_cn` |
| `--json` | 仅打印 JSON，便于脚本对接 |

---

## 项目结构

```
fetchMemeImage/
├── README.md                 # 本说明
├── fetch_memes.py            # 主入口：reddit / cn
├── fetch_memes_cn.py         # 中文：B 站搜索逻辑（也可单独执行）
├── 程序员摸鱼的故事.md        # 示例文案（可选）
├── memes/                    # 英文下载默认目录（运行后生成，可加入 .gitignore）
└── memes_cn/                 # 中文下载默认目录（同上）
```

上传到 GitHub 时，建议在仓库根目录添加 `.gitignore`，忽略 `memes/`、`memes_cn/` 下已下载的图片，避免大文件进仓库。示例：

```gitignore
memes/*
!memes/.gitkeep
memes_cn/*
!memes_cn/.gitkeep
```

---

## 预设说明（`--source reddit`）

| `--preset` | 版块组合 |
|------------|----------|
| `general`（默认） | `wholesomememes`、`memes`、`MadeMeSmile`（偏大众、轻松） |
| `story` | 与 `general` 相同（兼容旧参数） |
| `programmer` | `ProgrammerHumor`（程序员梗） |

---

## 常见问题：`git push` 提示 `Recv failure: Connection was reset`

这是**访问 GitHub 的网络被中断**（防火墙、运营商、未走代理等），不是仓库地址写错。可依次尝试：

1. **换稳定网络或开代理**  
   能正常打开 [https://github.com](https://github.com) 后再执行 `git push`。若使用 Clash / V2 等，请确认系统代理或 **为 Git 设置 HTTP 代理**（端口按你本机软件为准，常见 `7890`、`10809`）：
   ```bash
   git config --global http.proxy http://127.0.0.1:7890
   git config --global https.proxy http://127.0.0.1:7890
   ```
   不用代理时清除：
   ```bash
   git config --global --unset http.proxy
   git config --global --unset https.proxy
   ```

2. **改用 SSH 远程地址**（在已配置 [SSH 密钥](https://docs.github.com/zh/authentication/connecting-to-github-with-ssh) 的前提下，有时比 HTTPS 更稳）：
   ```bash
   git remote set-url origin git@github.com:chenmory/fetch_memes.git
   git push -u origin main
   ```

3. **尝试仅使用 HTTP/1.1**（少数网络环境下可缓解）：
   ```bash
   git config --global http.version HTTP/1.1
   ```

4. **检查 DNS**（如改为 `223.5.5.5`、`8.8.8.8`）或暂时关闭可能拦截 HTTPS 的安全软件后再试。

---

## 免责声明

- 图片与元数据来自第三方平台与网友，版权归原作者所有；本项目仅作技术演示，请勿用于商业用途或侵犯他人权益。
- 接口可用性、速率限制与内容合规性可能随平台政策变化，请以实际为准。

---

## 许可证

若你希望开源，可自行添加 `LICENSE` 文件（例如 MIT）。本仓库未默认包含许可证文件时，不构成任何授权承诺。
