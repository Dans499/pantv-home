# pantv-home

谣颂影视盒子（`top.pantv.tv`）的首页榜单数据仓库。

每天北京时间凌晨 4 点，GitHub Actions 自动运行 `fetch_netflix.py`，向 TMDB 拉取最新奈飞榜单、中文剧名、横竖海报，生成 `home_data.json` 并提交回本仓库。投影仪通过 jsDelivr 国内加速直接读取，不需要电脑挂机。

最终地址（仓库必须是公开仓库）：

```
https://cdn.jsdelivr.net/gh/Dans499/pantv-home@main/home_data.json
```

APK 里已经把这个地址写成默认值，并会自动加 `?v=天数` 绕过 jsDelivr 的 12 小时缓存。

---

## 一次性配置（约 5 分钟）

### 1. 建仓库

在 GitHub 新建一个 **Public** 仓库，名字必须是 `pantv-home`（如果你想用别的名字，需要同步修改 APK 里的默认地址）。

### 2. 申请 TMDB 密钥（免费）

1. 打开 https://www.themoviedb.org/signup 注册。
2. 登录后进入 Settings → API。
3. 申请一个 Developer API Key（用途随便填，比如 `home media center`）。
4. 复制 **API Key (v3 auth)**，或者 **API Read Access Token (v4 auth)**。

### 3. 添加 Actions Secret

仓库 → Settings → Secrets and variables → Actions → New repository secret：

- 名字：`TMDB_API_KEY`，值：v3 API Key
- 或者名字：`TMDB_BEARER_TOKEN`，值：v4 Read Access Token

只需要二选一。

### 4. 上传本目录

把本目录下的这些文件原样上传到仓库根目录：

```
fetch_netflix.py
home_data.json
.github/workflows/update.yml
README.md
```

注意 `.github` 是隐藏目录，用网页上传时可以直接把整个文件夹拖进去。

### 5. 先手动跑一次

仓库 → Actions → `Update Netflix home data` → Run workflow。

跑完后仓库根目录会出现新的 `home_data.json`，打开 jsDelivr 地址确认能看到 `"sections": [...]`。

之后每天北京时间 04:00 会自动跑，不需要电脑，也不需要登录 GitHub。

---

## 关于 GitHub 账号密码

GitHub 从 2021 年起**不再支持用账号密码推代码**，只支持 Personal Access Token（PAT）或网页上传。所以不要把账号密码写进脚本、配置文件或聊天记录里。

如果你想让别人/工具帮你推：

1. GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens。
2. 只勾选这一个仓库，权限给 `Contents: Read and write`（如果要改 workflow，再加 `Workflows: Read and write`）。
3. 用这个 token 当密码执行 `git push`，用完可以立即删除 token。

更简单的做法：直接用 GitHub 网页的 “Add file → Upload files” 上传，不需要 token。

---

## 常见问题

**Q：Actions 跑了但首页没变？**
A：jsDelivr 有缓存，APK 已经自动加 `?v=天数`；也可以打开一次
`https://purge.jsdelivr.net/gh/Dans499/pantv-home@main/home_data.json` 强制刷新。

**Q：60 天后定时任务会停吗？**
A：不会。脚本每次都会更新 `generated_at` 并提交，仓库每天都有 commit，GitHub 的 60 天无提交暂停规则不会触发。

**Q：TMDB 图片在国内加载慢？**
A：脚本默认用 `image.tmdb.org`。如果投影仪加载慢，可以在后续版本把 `IMAGE` 换成图片代理；榜单文字和搜索不受影响。

**Q：我想同时传到 Alist？**
A：在仓库 Secrets 里加 `ALIST_WEBDAV_FILE_URL`（完整的 WebDAV 文件地址，例如
`http://10.1.2.135:5244/dav/quark/盘影TV/home_data.json`）、`ALIST_USERNAME`、`ALIST_PASSWORD`。
脚本会额外 PUT 一份，失败不影响仓库提交。
