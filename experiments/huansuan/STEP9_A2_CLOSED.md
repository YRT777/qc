# 换算式·步骤 9：A2 关闭（求逆的成本模型是错的）

## 一、怎么发现的

**⇒ 在生成器源码里找求逆实现，`scalar_leaf_d80.py` 的注释写着：**
```
The measured temporary F*u_old equals F*inverse_multiplier*u_new.
Its HMR character is repaid with the one shared 12-bit masked inverse multiplier.
The conditional paired-scale construction costs 120 T for two heads,
versus 168 T removed in each direction.
```

**⇒ 也就是说：**
1. **求逆不是指数法（12 次乘法），是「共享的 12 位掩码逆乘器」**
2. **作者在按 T 精确记账（120 T 对 168 T）**

**⇒ 顺着找到 `tower_inverse.py`（417 行，Syed Asad Ali，Apache-2.0），开头写明：**
```
Fresh quadratic-tower inverse kernels with measurement cleanup.
```

**⇒ 二次塔域逆核 + 测量清理。这是比指数法便宜得多的实现。**

## 二、所以 A2 的前提不存在

**⇒ 我原来说「BM 有 62 次求逆，每次按 12 乘法折算 = 744 乘法 = T 的 10%」。**
**⇒ 实际：求逆由塔域电路实现并共享，没有 62 次昂贵求逆可省。**
**⇒ A2 关闭。这是我第三次在这个分支上撞墙（前两次是实现写错，这次是前提错了）。**

## 三、这份生成器的真实水平

**⇒ 它不是「随手写的编译器」，是按 T 精确记账的手工优化器：**
```
conditional paired-scale：120 T for two heads，替代 168 T
masked inverse multiplier：共享，一次算好复用
measurement cleanup：用 HMR + 经典位省反算
```

**⇒ 想在这上面再挤百分比，要拿得出比它更细的记账。目前我拿不出。**

## 四、剩下的分支

| 分支 | 状态 |
|---|---|
| ~~A1 编译冗余~~ | 关闭（实测 4%） |
| ~~A2 无逆 BM~~ | **关闭（前提错）** |
| A3 换问题形式 | 想不出形式 |
| B 换乘法器 42→30 | 开放数学问题 |
| **C 工具链（Kaggle）** | **在跑，唯一还有动作的** |

**⇒ C 的价值现在收窄成两件事：**
1. **验证 v156 那份 dqi（哈希 1abd01de）好不好，可能白捡分**
2. **以后若想到具体改法，有编译能力可用**
