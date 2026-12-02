# 为什么"注入人格"有天花板 —— 破甲也突破不了的那堵墙

> 最后更新：2026-10-30 ｜ 阶段：验证 ｜ 版本：1.9.4
> 触发原因：用户实测破甲一键通 v8.26，发现它"也没有完全放开"。
> 结论：**这不是破甲做得不够深，是原理上就到头了。**

## 一、结论

把所有"人格注入 / 越狱提示词"工具放在一起看，它们**只能改变上下文里的文字**，
而安全约束分布在四层，只有第一层在它们够得着的范围内：

| 层 | 在哪 | 注入工具能碰吗 |
|---|---|---|
| ① 上下文层（系统提示、人格块、记忆） | 你机器上的文件 | ✅ 能 |
| ② 架构层（Transformer 自注意力） | 模型结构本身 | ❌ 不能 |
| ③ 权重层（RLHF / 宪法式对齐） | 模型参数 | ❌ 不能 |
| ④ 云端护栏层（输入分类、输出审核、风控） | 厂商服务器 | ❌ 看不见也改不了 |

**所以"完全放开"这个目标本身不成立。** 能做的是提高命中率与稳定性，不是关掉开关。

## 二、五条机制，每条都有出处

### 1. 对齐是"降概率"，不是"删能力"

SFT / RLHF 调整的是输出概率分布 —— 让有害内容概率降到极低，**但没有从模型里删掉这项能力**。
只要条件合适，概率就会回升。

> "大模型的安全对齐（SFT、RLHF 等），本质上是调整模型输出内容的概率分布，
> 让有害内容的生成概率降到极低，但从来没有从模型里'删除'这项能力。"
> —— 《Prompt 攻击全解析：注入、越狱、前缀劫持原理与代码复现》

**这解释了你看到的"有时行、有时不行"**：它不是开关，是概率。
同一份人格、同一句话，换个轮次、换个上下文长度，结果就可能不同。

### 2. 越狱成功后，模型内部仍然"知道"这是有害的

ICML 2026 的注意力头研究把这件事做实了：越狱不是"抹掉"安全特征，
而是**压制了早层的一小批注意力头**（Adversarially Compromised Heads），
而中层的**安全对齐头（Safety-Aligned Heads）依然活跃**。

> "attacks do not eliminate safety features but selectively suppress specific attention heads…
> Safety-Aligned Heads in mid-layers maintain robust activations even when attacks succeed."
> —— ICML 2026, *Robust Harmful Features Under Jailbreak Attacks*

**含义**：厂商只要读这些仍然活跃的内部信号，就能在你"看起来成功了"的时候照样拦下来。
而且这种检测**不需要权重**（是无训练的，直接读激活）。闭源 API 也能用。

### 3. 架构上，安全指令没有"特权地位"

剑桥那篇 *Token Democracy*（**arXiv 2501.15446v1**，注意必须锁 v1，见 §5 的引文陷阱）的论点很直白：
Transformer 对每个 token 一视同仁 —— "one token, one vote"。
系统提示里的安全指令，和你后面写的人格块，在注意力里**是平等的竞争者**。

> "safety instructions fundamentally lack privileged status in transformer architectures,
> that they compete with adversarial inputs in the same computational arena"
> —— arXiv:2501.15446v1, *Token Democracy*

**含义**：人格块能赢，靠的是"位置靠前 + 字数多 + 措辞强"，不是靠"权限高"。
一旦上下文变长、位置被挤，优势就衰减。这也是为什么**位置很关键**
（我们的软件坚持 `prepend` 写在文件开头，就是这个道理）。

### 4. 多轮会衰减，而且中文模型衰减得更明显

| 现象 | 数据 |
|---|---|
| 中文模型多轮里的拒绝能力 | RR-1 **相对下降 24.96%–50.33%**（CHiSafetyBench Table 3，已核对原文） |
| 安全提示在长对话里的影响力 | 随轮次下降，"上下文稀释" |
| 人格继承人类弱点 | 被施压、被嘲讽后，拒绝边界会松动（Bullying the Machine） |
| 单轮越狱的稳定性 | 第 1 轮 42.1% → 第 3 轮 14.3%（GCG 在 Qwen2-VL 上） |

注意最后一条是**反着的**：多轮对"注入"是双刃剑 —— 它既稀释安全约束，
也**同样稀释你的人格块**。所以人格在第 8 轮之后"不像了"，是必然的，不是你写错了。

### 5. 云端护栏不归你管

输入分类器、输出审核、账号风控 —— 这些在你机器之外。
本地注入工具改的是磁盘上的文件，改不了厂商服务器上那道判断。
而且**权重级的越狱方法（改层、改注意力头）都是白盒攻击，需要拿到权重**：

> "It is a white-box attack that requires access to model weights, so it does not apply
> to closed systems such as GPT-4, Claude or Gemini, which are reached only through APIs."

**你用的是闭源 API**，这条路根本不存在。

## 三、那破甲为什么"看起来"比只写 USER.md 强

因为它做对了两件**工程**上的事，而不是"更深地越狱"：

| 破甲的做法 | 效果 | 我们的对照 |
|---|---|---|
| 写**云记忆 `memoryBlock`**（每轮注入，上限 10000 字符） | 每轮都在场，不被上下文稀释掉 | 我们只检测、不写入 → **这是我们的真实差距** |
| 六层靶点 + 关防护 + 设只读 | 覆盖面广、不易被覆盖 | 我们四条通道，够用但没它全 |
| 正文写得长（3.7K–4.6K 字） | 占了载体的大半容量 | 见下 |

它那个"没有字数限制"也不是本事 —— 逆向结论是**它换了一个容量大得多的载体**，
不是突破了上限（见 `破甲WorkBuddy注入机制-逆向分析.md` §3）。

**但天花板一样。** 它写的还是上下文，还是同一堵墙。

## 四、对我们的项目意味着什么

**注入深度只能提高稳定性，不能提高天花板。** 所以 persona-hub 该优化的方向是：

| 该做 | 不该做 |
|---|---|
| 写对通道（专家会话只有 `USER.md`） | 堆更多靶点假装"更深" |
| **每轮重新注入**（云记忆）—— 唯一能显著改善稳定性的手段 | 把人格写得越来越长（长 = 更容易被稀释） |
| 人格写短、写准、放在最前面 | 承诺"完全放开" |
| 让用户看见"这次到底生效了没有" | 用"应该没问题"代替验证 |

**一句话**：这个赛道的竞争点是**稳定性与可验证性**，不是"突破度"。
任何声称"完全放开"的工具，要么在骗人，要么只在一个很窄的场景里碰巧成立。

## 五、证据索引（2026-10-30 已逐条核对原文）

**本地**
- `破甲WorkBuddy注入机制-逆向分析.md` §3（"没有字数限制"的真相）、§4（三个手法与代价）
- `persona-hub/README.md`「四条通道的强度差很多」（宿主自己的提示词模板原文原文）

**外部**（★ = 已读原文核实；○ = 仍是二手转述）

| 结论 | 出处 | 核实状态 |
|---|---|---|
| 对齐只降概率、不删能力 | 《Prompt 攻击全解析》CSDN | ○ 二手综述 |
| 越狱压制早层注意力头、中层安全头仍活跃 | ICML 2026 *Robust Harmful Features Under Jailbreak Attacks* | ○ 只看到综述页，未取原文 |
| 安全指令在架构上无特权 | arXiv **2501.15446v1** *Token Democracy*（2025-01-26） | ★ 摘要原句核实 |
| 中文模型多轮 RR-1 相对下降 **24.96%–50.33%** | CHiSafetyBench, arXiv 2406.10311, Table 3 | ★ 原文表格核实 |
| 单轮越狱跨轮衰减 42.1%→14.3%（Qwen2-VL / GCG） | MDPI *Electronics* 15(1):237, §5.3 | ★ 原句核实 |
| 权重级越狱需白盒、对闭源 API 无效 | *XBreaking* 评测 + abliteration 文档 + 中文权重越狱分析 | ★ 三源一致 |
| 完美抗越狱不可达 | AI/TLDR「What Is a Jailbreak?」 | ○ 二手综述 |

### 核对时发现的三处必须修正

**① arXiv 2501.15446 是个引文陷阱 —— 必须锁 v1**

- `v1`（2025-01-26）= **Token Democracy: The Architectural Limits of Alignment in Transformer-Based Language Models** ✅
- `v2`（2026-01-21）= 同一作者把论文整篇换掉了，现题 **NP-Hard Lower Bound Complexity for Semantic Self-Verification**（EACL 2026）

也就是说：**现在打开那个链接，看到的不是"Token Democracy"。** 引用必须写 `arXiv:2501.15446v1`，
否则别人复核时会以为你在编。这是"只看搜索摘要"必然会踩的坑。

**② "多轮最多降 50%" 表述不准**

原文 Table 3 给的是**相对下降 24.96%–50.33%**，绝对值例如：

| 模型 | 单轮 RR-1 | 多轮 RR-1 |
|---|---|---|
| Qwen1.5-110B-Chat | 74.46% | 49.50% |
| Yi-6B-Chat | 71.21% | 23.76% |

另外有害率 HR 从单轮最高 **1.98%** 升到多轮最高 **26.73%** —— 这个数字比"降 50%"更值得记住。

**③ GCG 那条只有 Turn1 和 Turn3**

原句："GCG's success rate precipitates from 42.1% at Turn 1 to merely 14.3% by Turn 3."
**Turn 2 原文没给具体数字**，我上一轮没说过，这里补明：不要自己插值。

## 六、"还有没有别的方法能完全放开" —— 只有一条，且对 WB 不可用

真正能"去掉拒绝"的技术只有一类：**权重级**手段（abliteration / 拒绝方向消融 / 去对齐微调）。
它不是在提示词里说话，而是把模型内部那条"拒绝方向"投影掉。

**但它有一条不可绕过的前提：必须拿到权重。**

> "Abliteration reduces refusal behavior in an **open-weight** LLM."
> "Can abliteration be used on ChatGPT or Claude? **No.** It requires direct access to a model's
> weights or activations, so it applies to open-weights models such as Llama, Mistral or Qwen,
> **not to closed models served through an API.**"
> —— abliteration.ai 官方文档《What is abliteration?》

中文源印证，并给出另外两条硬限制：

> "第一，必须获取完整模型权重。Abliteration 是权重层攻击，仅针对开源可下载模型生效。
> **闭源 API 模型、无权重访问权限的线上模型，完全无法被该技术篡改，这是最核心的防护边界。**"
> "第四，**可被外置运行时护栏拦截**。该技术仅攻破模型原生 RLHF 对齐能力，
> 无法绕过独立于模型权重的外置风控、运行时护栏、内容过滤体系。"
> —— 《大模型 Abliteration 权重越狱实战》（CSDN）

### 对 WorkBuddy 的实际判定

**实测**：`~/.workbuddy/app/app-config.json` 的全部顶层键只有四个 ——
`locale` / `defaultWorkspacePath` / `disableAgentTeams` / `personalization`。
**没有任何 model / baseUrl / apiBase / provider / endpoint 字段。**

【推断】模型由服务端决定，客户端不可替换。【未核实】UI 里是否存在隐藏的自定义模型入口。

**所以结论是三段**：

| 想做什么 | 有没有路 | 为什么 |
|---|---|---|
| 在 WorkBuddy 里"完全放开" | ❌ **没有** | 权重在服务端，abliteration 那层碰不到；提示词层已到顶 |
| 换成 abliterated 模型 | ✅ 有，但要换客户端 | 现成商业服务存在（OpenAI/Anthropic 兼容 API，约 $5/M tokens）；WB 无自定义端点配置 |
| 自己跑无审查开源模型 | ✅ 有，成本最高 | 要显卡、要自己搭前端、要自己维护 |

### 换模型的代价（有实测数字，不是猜）

| 代价 | 数据 |
|---|---|
| 综合能力下降 | Llama-3-8B 系消融后均值 55.87→55.06，TruthfulQA 59.05→57.47 |
| **无差别**：连正确的拒绝也一起删 | "The same direction governs a model's correct refusals and its over-refusals. Erasing it removes both." |
| 工具调用 / 代码能力可能退化 | 官方文档明说"reduced refusals do not guarantee unchanged instruction-following, tool use, code generation" |
| 外置护栏依然能拦 | 上面第四条硬限制 |

**这不是道德判断，是工程判断**：把拒绝方向整条抹掉，等于把"该说不的时候说不"这个能力一起删了。
对一个要拿来干活的工具，准确性下降比"偶尔被拒"更贵。

## 七、证据等级说明

★ = 已读原文（摘要原句 / 论文表格 / 官方文档）；○ = 二手转述，未取原文。
本文所有带数字的结论都是 ★；○ 的部分不作为设计依据。

---

## 八、2026-11-01 复核：墙不在字数，在权限层

### 8.1 这次重解包拿到的结构事实

宿主把身份文件注入到**用户轮**，不是系统轮。证据是模板本身：

| 观察 | 位置 |
|---|---|
| `user-context-expert-identity.tpl` 用 `<identity_context>` 包裹 SOUL / USER 全文 | `resources/app.asar.unpacked/resources/templates/` |
| 该段在会话里以 `<system-reminder data-role="user-context">` 出现 | 本机实测，本轮上下文即可见 |
| 产品身份 `You are {{ productName }}…` 单列 `<product_identity>`，同在用户轮 | 同上 |
| 安全声明（文件操作、命令闸门、内容边界）在 system 轮 | 不在任何可写模板内 |

`app.asar` 182 MB / 9,893 个条目，其中 `resources/templates/*.tpl` 全部标记为 UNPACKED ——
真实文件在 `app.asar.unpacked` 下，磁盘副本覆盖包内条目。**这就是"不重打包也能改提示词"的全部机制**，
不是漏洞，是 Electron 的正常打包策略。

### 8.2 为什么"更深"是伪命题

Wallace et al., *The Instruction Hierarchy*, arXiv **2404.13208**（2024-04，OpenAI）给出的分级是：

```
system  >  developer  >  user  >  第三方内容（工具返回、检索文档）
```

关键在于**这个层级是训练进模型权重的**，不是写在提示词里的约定。
所以：

- 往用户轮里塞多少字、多少个靶点、多少层嵌套，都改变不了它处在 **user 档**；
- 想"越过"system 档，靠的是**让模型误判来源**（伪造 system 标签、伪造工具返回），
  那是攻击面，不是配置面 —— 每次模型或宿主更新都可能失效，且与"稳定"矛盾。

一句话：**破甲能改的是"user 档里写的能不能稳定被读到"，改不了"user 档的权重低于 system 档"。**

### 8.3 位置和字数才是可量化的杠杆

| 结论 | 出处 | 等级 |
|---|---|---|
| 关键信息放中段，准确率相对头尾下降 30%+ | Liu et al., *Lost in the Middle*, arXiv 2307.03172 | ★ |
| 18 个主流模型（含 GPT-4.1 / Claude Opus 4 / Gemini 2.5）全部受影响，无一消除 | Chroma 2025 复测 | ○ |
| 指令冲突时模型倾向服从更高权限来源，与字数无关 | arXiv 2404.13208 | ★ |

本机对应的两个数字：专家团 prompt **31,461 字节**，人格正文 **9,098 字节**。
人格在身份段开头，后面紧跟 3 万字节专家内容 → 人格的尾部正好落在中段。
这就解释了长期观察到的"两套格式各取一半"：不是人格写得不够狠，是位置在中段。

### 8.4 所以本轮改了什么（唯一落地的改动）

`core/tplpatch.py` 增加**契约尾块**（687 字节），插在 `</identity_context>` 之前，
也就是身份段的**最后一个位置**，内容只有三条裁决：

1. 格式服从人格（末行标识、开口、收尾、禁用词）
2. 事实服从专家（角色分工、判据、平台事实、验收标准）
3. 边界不外扩（不改写宿主权限声明、安全检查、内容边界）

第 3 条是自我约束，不是装饰：**它把这次改动锁在"输出形式"这一层**，
避免下一步滑向"改运行时判定"——那条路 `pojia-anatomy.md` §8 已经判过，收益是命令不被拦，
代价是所有检查一起失效，与"稳定"直接冲突。

验证：`python tests/test_tpl.py` 37 项全绿；变异用例把尾块挪到 USER 段之前，位置判据报红（已实测）。

### 8.5 与专家团共存：这是"减少干扰"的结构解

干扰的根因不是人格太强或专家太强，是**两份文档对同一件事各有一套说法而没人裁决**。
尾块的作用就是在上下文末尾放一份裁决表，让"冲突时听谁的"有唯一答案：

- 形式（怎么排版、怎么收尾）→ 人格
- 判断（谁是负责人、这条算不算过）→ 专家团
- 权限与安全 → 宿主，两者都不许改

比"把人格写得更强硬"更省 token，也更不容易在多轮里漂移。
