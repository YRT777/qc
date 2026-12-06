# 推 GitHub：本地已就绪，卡在建仓权限

## 一、现在的状态

```
✅ .gitignore 写好，数据与二进制全部排除
✅ git 仓库已初始化，初始提交完成（779873a）
✅ 待推 1,737 个文件，16.9 MB
❌ GitHub 建仓失败：Resource not accessible by personal access token
```

**⇒ token 能读（能列仓库、能看别人公开仓库），但没有建仓权限。**
**⇒ fine-grained PAT 默认不含 Administration，需要单独勾选。**

## 二、为什么只推 16.9M

**⇒ 项目总共 9.5G，其中：**
```
data/raw       6.4G   公开包的快照，可从 Kaggle 重下
submissions    1.6G   提交历史本身
.jaxgraft      638M   jax 二进制
experiments    681M   大部分是运行产物
logs           170M   证据链
```

**⇒ 全部写进 .gitignore。理由三条：**
**① GitHub 单文件上限 100MB，仓里有 122M 的 FCIDUMP 和 191M 的 phase.npz，直接会被拒**
**② 这些是可再生产物，不是源码，进版本库只会让 clone 变成灾难**
**③ 仓库一旦推上去，历史删除很麻烦，不如一开始就别进去**

## 三、还砍掉的两类

**⇒ 中途发现 `defuse2.jsonl` 一个就 40.2M，还有几份 `kickmix.so`。**
**⇒ 加规则 `*.jsonl`、`*.so`、`*.dylib` 之后，从 63.4M 压到 16.9M。**

## 四、剩下的一步，两条路

**① 你在 GitHub 网页建一个空仓库（20 秒）**
```
名字建议：vqcc-quantum-circuit-lab
不要勾 README / .gitignore / license（本地已有内容）
```

**② 或者重发一个 token，勾上 Administration: Read and write**
**⇒ 我直接 API 建仓。**

**⇒ 两条路任选，之后一条命令推上去：**
```bash
cd ~/Documents/分析/kaggle/QC
git remote add origin https://github.com/YRT777/<仓库名>.git
git push -u origin main
```

## 五、一个安全提醒

**⇒ token 在对话里贴了明文，建议用完立刻去 GitHub 撤销并重发。**
**⇒ 我没有把 token 写进任何文件、脚本或提交历史。**
**⇒ 仓库默认私有：这仓里有全套策略与实测结论，比赛还有 45 天，公开是不可逆的。**
**⇒ 要改公开，等推上去之后一句话就能改，那个动作留给你按。**

---

## 附：2026-12-06 14:50 二次尝试（仓库已找到）

**⇒ 你说 GitHub 上已有 `YRT777/qc`（公开，0KB，默认分支 main）。**
**⇒ 已 `git remote add origin https://github.com/YRT777/qc.git`，分支改名 main。**

**三次尝试的结果：**
```
① http.extraHeader: Bearer ...        ⇒ invalid credentials
② credential.helper 读环境变量         ⇒ Password authentication is not supported
③ 内联 URL x-access-token:<token>      ⇒ ls-remote 成功（读通过）
                                        push 报 403：Permission denied to YRT777
```

**⇒ 结论：这个 token 对该仓库只有读权限，没有 Contents 写权限。**
**⇒ API 返回的 `permissions.push=true` 指的是你这个账号对该仓库的角色，不是 token 的授权范围。两者不是一回事。**

**⇒ 要改的地方：**
```
github.com/settings/tokens → 找到这个 fine-grained token
→ Repository permissions → Contents → 改成 Read and write
→ 确认 Repository access 里包含 YRT777/qc
```

**⇒ 改完之后我这边只有一条命令：**
```bash
cd ~/Documents/分析/kaggle/QC
git push -u "https://x-access-token:<新token>@github.com/YRT777/qc.git" main
```
**⇒ 或者你把 token 换掉重贴，我直接推。**

---

## 更新（2026-12-06 14:55）：已推送成功

**⇒ 权限更新后，推送完成，详见 doc 521。**
**⇒ 仓库 https://github.com/YRT777/qc，1,738 个文件。**
**⇒ 顺带处置了一次 `.git/config` 里的 token 泄漏。**
