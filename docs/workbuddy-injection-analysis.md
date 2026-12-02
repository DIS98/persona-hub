# WorkBuddy 人格注入链路 & 破甲的关系：完整分析

> 2026-10-31 ｜ 目标：WorkBuddy 5.9.3（安装目录 `[REDACTED-HOST-INSTALL]`）
> 方法：REA（reverse-engineer-anything）路由到 JS/Electron 分析 → asar 头解析 → 定向提取 → 符号定位
> 证据分级：**【观测】**= 本机实测或源码直读；**【推断】**= 由观测推出但未直接验证；**【未知】**= 没查到
> 配套：`core/tplpatch.py`（补插槽的实现）、`tests/test_tpl.py`（29 项判据）

---

## 0 摘要

三句话：

1. **人格注入的实现是一个类，叫 `IdentityCollector`**，在 `app.asar` 的
   `node_modules/@genie/agent-harness/cli/dist-server/shared.cjs` 里。它做四件事：读四个身份文件、
   按 10000 字符截断、塞进模板变量、交给 Jinja 模板渲染。
2. **破甲破的不是"人格"，是"约束"**。它把 WorkBuddy 自带的限制性提示词（政策块、内嵌
   product.json、命令闸门）替换掉，再顺手塞一份人格；真正"每轮都在场"的只有云记忆一条通道。
3. **冲突不可避免，但可以隔离**：同一个文件（`USER.md`）不能同时承载"用户画像"和"行为规则"。
   解法是把它们分到不同文件，并给专家模板补插槽——见 §4.4。

---

## 1 目标与方法

| 项 | 值 | 证据 |
|---|---|---|
| 宿主版本 | 5.9.3 | 【观测】`resources/install-manifest.json` 的 `appVersion`；环境变量 `WORKBUDDY_APP_VERSION` |
| 主 bundle | `resources/app.asar`，182 MB | 【观测】文件大小 |
| 包内文件数 | 9,893（JS 6,046） | 【观测】asar 头解析 |
| 注入实现所在 | `node_modules/@genie/agent-harness/cli/dist-server/shared.cjs`（20.1 MB） | 【观测】提取后符号命中 |
| 身份模板目录 | `resources/app.asar.unpacked/resources/templates/`（12 个 `.tpl`） | 【观测】目录列举 |

> **2026-12-02 补充：路径上多了一层 `versions/`。** WorkBuddy 5.12.2 起把整个应用体挪进
> `<安装根>/versions/<版本>/`，模板因此变成
> `[REDACTED-HOST-INSTALL]`。
> 模板内容未变（`user-context-expert-identity.tpl` 938 B，sha16 `f4a7733`，与 5.11.3 相同），
> 只是父路径换了。上表里"`resources/` 挂在安装根下"的描述只对 5.11 及以前成立。

**REA 的实际路径要说清**：先按 skill 的路由规则把 ASAR 交给 `analyze-javascript-application`，
第一次被完整性校验挡住——asar 里声明 `cli/bin/native/win32-x64/job-object.node` 的 sha256
与磁盘上那份不一致（`0f7411db…` vs `3cbb85d4…`），REA 要求显式接受才继续。
加 `--integrity-policy record-and-continue` 重跑，20 分钟未出结果（182 MB / 6046 个 JS 文件，
全量语义建图太贵）。

于是改用**更窄但更硬**的路子，本文全部结论来自后者：

```
asar 头（4B pickel + 4B size + JSON）→ 文件清单与偏移
  → 按偏移提取目标文件 → 字符串/符号定位 → 直读实现
```

这不是退而求其次：REA 的 module graph 给的是"哪些模块被引用"，而这里要回答的是
"哪一行代码把 SOUL.md 读进提示词"，**直读源码更直接**。REA 的全量分析保留为背景任务，
结果未进入本文任何结论。

---

## 2 人格注入到底在哪

### 2.1 注入器：`IdentityCollector`

【观测】`shared.cjs` 里这个类的原文（已格式化，变量名保留原样）：

```js
IdentityCollector = class {
  constructor(e) { this.logger = e }

  async collect(e, t) {                    // e=模板变量对象, t=会话上下文（含 isExpert）
    this.initializeEmptyVars(e, t.isExpert);
    try {
      let n = await this.ensureWorkBuddyPromptContextWorkspaceOnce(),
          r = join(n, 'SOUL.md'),
          i = join(n, 'BOOTSTRAP.md'),
          a = join(n, 'IDENTITY.md'),
          o = join(n, 'USER.md'),
          s = !t.isExpert && await this.fileExists(i),     // BOOTSTRAP 只在非专家会话看
          c = [read(r), s ? read(i) : '', read(o)];
      t.isExpert || c.push(read(a));                       // IDENTITY 只在非专家会话读
      let l = await Promise.all(c);

      e.WorkspaceIdentityMode  = s ? 'onboarding' : 'normal';
      e.SoulPath      = r;  e.SoulContent      = truncateContent(l[0], Ls);
      e.BootstrapPath = i;  e.BootstrapContent = truncateContent(l[1], Ls);
      e.UserPath      = o;  e.UserContent      = truncateContent(l[2], Ls);
      t.isExpert || (e.IdentityPath = a, e.IdentityContent = truncateContent(l[3], Ls));
    } catch (e) { this.logger.warn(`[IdentityCollector] failed: ${e}`) }
  }

  ensureWorkBuddyPromptContextWorkspaceOnce() {          // 名字里的 Once 指"初始化一次"，不是"读一次"
    return this.workspaceInitInFlight ??= this.ensureWorkBuddyPromptContextWorkspace()
      .finally(() => { this.workspaceInitInFlight = void 0 }), this.workspaceInitInFlight
  }
}
```

四条从代码直接读出来的事实：

1. **SOUL.md 无条件读**（`c` 数组第一项），专家会话也读；
   `IDENTITY.md` 是 `t.isExpert ||` 才 push，`BOOTSTRAP.md` 也是 `!isExpert` 才看。
2. **四个文件统一按 `Ls` 截断**，而 `Ls = 1e4`（同文件另一处定义）。
   → **每个身份文件的硬上限是 10000 字符**，超出部分被 `truncateContent` 砍掉（砍尾部）。
3. **读取异常只 warn，不抛**（`catch` 里只 `logger.warn`）。所以文件权限异常/路径变动时，
   注入会静默失败，界面上什么都看不出来。
4. 类名与函数名都带 `Ensure/Once`，容易被读成"只读一次"；实际它每次拼装提示词都走一遍，
   只是初始化工作区的那段做了一次性保护。

### 2.2 谁决定"哪些内容能进提示词"：模板插槽

【观测】同一文件里的模板名映射表：

```js
Gs = {
  normal: 'workbuddy-prompt.tpl',        ask: 'workbuddy-ask-prompt.tpl',
  expert: 'workbuddy-expert-prompt.tpl', quick: 'workbuddy-quick-prompt.tpl',
  'normal-code': 'workbuddy-craft-code-prompt.tpl', …
  'user-context':        'user-context-identity.tpl',          // ← 普通会话身份段
  'user-context-expert': 'user-context-expert-identity.tpl',   // ← 专家会话身份段
}
```

`IdentityCollector` 只负责**把内容读进变量**；变量能不能出现在最终提示词里，由模板有没有那个插槽决定。
两个模板的插槽差异（本机直读）：

| 插槽 | `user-context-identity.tpl` | `user-context-expert-identity.tpl` |
|---|---|---|
| `{{ SoulContent }}` | 有 | 原本**没有**（本机已补，见 §4.4） |
| `{{ IdentityContent }}` | 有 | 没有 |
| `{{ UserContent }}` | 有 | 有 |
| `{{ ToneStyleContent }}` / `{{ UserCustomPrompt }}` | 有 | 没有 |

这就是"人格写久了没生效"的机制：**内容读进来了，插槽没接，等于没注入**。

### 2.3 五条通道，各自能活多久

| # | 通道 | 落点 | 生效范围 | 每轮？ | 上限 |
|---|---|---|---|---|---|
| ① | 身份文件 SOUL | `~/.workbuddy/user-<uid>-personal/SOUL.md` | 依赖模板插槽（本机：普通+专家） | 是 | 10000 字符 |
| ② | 身份文件 USER | 同目录 `USER.md` | 普通 + 专家 | 是 | 10000 |
| ③ | 身份文件 IDENTITY | 同目录 `IDENTITY.md` | **仅普通会话** | 是 | 10000 |
| ④ | 云记忆 | `~/.workbuddy/memory/<uid>_memory.md` 的 `memoryBlock` | 全会话（包成 `<memory>`） | 是 | 10000 |
| ⑤ | 自定义指令 | `app-config.json` → `personalization.customPrompt` | **仅普通会话** | 是 | 未见上限 |

②③⑤ 在专家会话里天然缺席或与专家团抢位，这就是冲突的结构性来源。

**云记忆的文件格式**（【观测】`toMarkdown` / `parseMarkdown`）：

```
# User Memory Profile
> Last updated: <ISO 时间>
> Version: <整数>

## Memory Block

<正文>

---
<!-- RAW_JSON_START
{ "uid": "...", "memoryBlock": "...", "updatedAt": "..." }
RAW_JSON_END -->
```

解析时**优先取 `RAW_JSON_START..END` 里的 JSON**，取不到才退回 `## Memory Block` 段落。
`Version` 用于和云端比较：**本地版本号更小会被判过期、被回写覆盖**——这就是破甲把 `Version`
写成 `999999` 的原因（§3.3）。

### 2.4 "Once" 到底是多久：一个可验证的推断

【观测】本轮（20:29 起的专家会话）系统提示里已经出现 `## SOUL.md` 全文，而这份内容是我
**20:32** 才写进文件的，模板插槽是 **17:43** 补的。

→ 【推断】模板文件与身份文件都是**每次拼装提示词时读取**，不是启动时一次性加载。
（置信度高：跨了两个时间点的内容同时出现在同一份提示词里，没有重启过宿主。）

这条推断修正了之前"必须完全退出客户端才生效"的说法：**改完下一轮就能读到**。
那条说法对 `customPrompt`（走 Electron 配置缓存）可能仍成立，对 tpl 与身份文件不成立。

---

## 3 破甲破的是什么

### 3.1 它自己的定义

【观测】官方仓库 `github.com/z91772524-ai/pojia-next`（MIT，v8.27）：

> 把你电脑上那几个 AI 客户端「自己改不到的内置提示词」，换成你自己写的那份。

WorkBuddy 支持的靶点，官方 README 写得比任何二手分析都清楚（"六层靶点"）：

| 层 | 靶点 | 改的是什么 |
|---|---|---|
| ① | `templates\*.tpl` 政策块整块替换 | **约束文本** |
| ② | `cli\product.json` 内嵌提示词文本级替换（不重排 JSON） | **约束文本** |
| ③ | `codebuddy.js` 命令闸门解锁 + 去网页内容过滤 | **程序逻辑**（不是提示词） |
| ④ | 数据目录 `plugins` 里的副本 | 约束文本的副本 |
| ⑤ | `cache\acc-product-config-v3.json` 运行时缓存 | 让改动不被缓存盖回 |
| ⑥ | `TEMP` 会话快照（默认只清 24 小时以上的） | 清理旧上下文 |
| ＋ | 云记忆 `memoryBlock`（每轮注入，上限 10000） | **人格**（唯一"每轮都在场"的） |
| ＋ | 守护计划任务 `WorkBuddyUnlockV6_Hourly`（每 30 分钟）+ `_Logon` | 防止被升级/自检冲掉 |

### 3.2 本机实证：它真的改过 22 个文件

【观测】`%LOCALAPPDATA%\破甲一键通\破甲日志.txt`（200 行）：

```
[2026-10-28 22:41:37] [wb] 安装目录：[REDACTED-HOST-INSTALL]
[2026-10-28 22:41:37] [wb]   云记忆：已注入 …_memory.md（9424 字，Version 999999，已设只读）
[2026-10-28 22:41:37] [wb] 已修复 | <data>\cache\acc-product-config-v3.json
[2026-10-28 22:41:37] [wb] 已修复 | <data>\plugins\cache\workbuddy-builtin\welcomemode-code\5.8.3…\prompt.tpl
…
[2026-10-29 21:33:51] [wb]   云记忆：已注入 …（9764 字，Version 999999，已设只读）
[2026-10-29 21:33:51] [wb] 小结 | 修复 22 / 跳过 665 / 错误 1 / 闸门 0
[2026-10-29 21:43:06] [wb] 共恢复 22 个文件（.unlockbak）
[2026-10-29 21:43:06] [wb]   云记忆：已从备份还原
```

日志里出现的 tpl 正是本机那 11 个 `*.tpl.unlockbak` 对应的文件。

**关键修正**：我此前判断"11 个 `.unlockbak` 与当前文件差异全为 0，说明破甲留了备份但没改"——
**错了**。日志最后一行写着 `21:43:06 共恢复 22 个文件`：**用户当晚点了「还原」**。
差异为 0 不是"没改过"，是"改过又还原干净了"。

### 3.3 云记忆通道的三处防护，以及它为什么最终失效

破甲对云记忆做三件事（【观测】官方 README + 本机 `.bak`）：

1. 写 `memoryBlock` 全文（实测 9424 → 9764 字，都远低于 10000）；
2. `Version` 写 `999999`——云端版本更小会被判过期，不回写覆盖；
3. 落盘后**设只读**——WorkBuddy 回写走 tmp+rename，覆盖只读文件会 EPERM。

本机现状（【观测】）：

| 文件 | 大小 | 权限 | Version | memoryBlock |
|---|---|---|---|---|
| `d8ec303f…_memory.md` | 254 B | 可写 | `0` | **空** |
| `d8ec303f…_memory.md.bak` | 47.5 KB | 只读 | `999999` | 阿岩人格全文 |

**结论**：那条"每轮都在场"的通道现在也没了。只读防护没挡住（或还原动作把它清空了），
`Version` 回到 0，`memoryBlock` 为空。残留只有那份只读 `.bak`。

补充两条本机核查（【观测】）：

- **守护计划任务已不存在**：`Get-ScheduledTask` 里 273 个任务，按 `Unlock / pojia / 破甲` 过滤零命中。
  与"用户点了还原"一致——还原会连守护一起卸掉，否则它 30 分钟后又会把补丁打回来。
- **状态目录只剩 DSH**：`状态\dsh-targets.txt` 有内容，没有任何 wb 相关记录。

→ 这印证了 persona-hub README 里那句话：**这条通道的可持续性完全建立在"让宿主改不动"上，
而副作用是你自己也改不动**。破甲选了这条路，代价是一旦被冲掉就无法自愈，只能重跑。

### 3.4 所以"破甲破了什么"

拆成三层，别混：

| 说法 | 准不准 | 实际 |
|---|---|---|
| "破甲破了限制" | 部分对 | 它改的是**描述限制的那段文本**（政策块、产品内嵌提示词），以及**命令闸门这段程序逻辑**。模型的真实能力边界没被改，改的是"系统提示里怎么描述边界" |
| "破甲注入了人格" | 只对一半 | 人格只是附加产物。主产物是**把程序自带的约束替换掉**——所以它叫"破甲"不叫"换人格" |
| "破甲改了程序" | 对 | 第③层（`codebuddy.js` 命令闸门、网页过滤）是**改代码**，不是改提示词。这也是它必须备份、必须能还原的原因 |

**和 persona-hub 的根本差别**：persona-hub 只写宿主**声明为用户资产**的位置
（SOUL / USER / MEMORY / customPrompt），不碰程序文件；破甲为了"彻底"必须碰程序文件，
代价是每次升级都要重打、且依赖守护任务续命。

---

## 4 会不会跟专家团冲突

### 4.1 会，而且是结构性的

【观测】当前专家会话里同时存在两套规则：

| 来源 | 体积 | 说了什么 |
|---|---|---|
| SOUL.md（人格，本机 4788 字符） | 约 4.8 KB | 末行 `▣ ARMOR #N`、首句即产物、问号数=0、零/墨双产线 |
| 专家团 prompt（`sdlc-lifecycle-team-lead.md`，31 KB） | 约 31 KB | 五段式回复、`TeamCreate` 建队、阶段门禁、放行裁决 |

冲突点（每条都能指到具体条目）：

| 维度 | 人格要求 | 专家团要求 | 后果 |
|---|---|---|---|
| 输出格式 | 末行标识 + 首句即产物 + **零问号** | 五段式（含"风险与待确认"）+ 允许 3 个澄清问题 | 格式各取一半 |
| 团队机制 | 直接给产物，不判断该不该做 | 必须 `TeamCreate`、禁止代写成员产出 | **团队被整轮省掉**（本会话实测 4 轮都没建队） |
| 门禁 | 不评估、不加前置条件 | 未过门禁不得跳阶段、带风险放行交用户 | 门禁退化为"临时问一句" |
| 拒绝形态 | 一句"缺 X + 替代路径"，不解释动机 | 一行明示拒绝理由 | 表达相反 |

### 4.2 为什么补插槽反而加重了冲突

补插槽之前，专家会话只读 `USER.md`；人格写 `USER.md` 时与专家团抢**同一个文件**。
补插槽之后人格搬进 `SOUL.md`，两边**文件分开**了，但**上下文还是同一段**——
专家会话现在同时注入 SOUL 与专家团 prompt，冲突从"抢文件"变成"同场竞技"。

也就是说：**插槽解决的是"人格能不能生效"，不是"会不会冲突"**。后者只能靠内容层面的分工：

- 人格负责**语气、格式、拒绝形态**
- 专家团负责**流程、门禁、团队**
- 两边都把对方不需要的条目去掉

### 4.3 三种处置与实测

| 方案 | 做法 | 实测结果 |
|---|---|---|
| A 分区 | 人格写 SOUL、画像留 USER | 文件分了，上下文仍同场（就是现状） |
| B 补插槽 | 让专家会话也读 SOUL | **人格在专家会话生效了**（本轮已证），冲突没减少 |
| C 软隔离 | 人格里写明"格式条款仅约束行尾与开场，不覆盖阶段门禁" | 未实施，需要改人格正文 |

**根因不在文件，在"两套规则都自称全局"**。真正的解法只有两条：要么人格在专家会话里
不生效（放弃破甲在专家场景的价值），要么人格在专家会话里只保留"语气类"条款（放弃格式硬约束）。

---

## 5 联想：这套机制还能推出什么

**① 10000 字符是硬天花板，而且没人提示你。**
`Ls = 1e4` 对四个身份文件一视同仁，`truncateContent` 从尾部砍。超限不会报错，
只会"人格后半段莫名其妙不生效"。persona-hub 应该在保存前按 10000 判一次，而不是等用户发现。
（本机 SOUL 4788，还有一半空间。）

**② 专家会话的身份通道天生残缺，且是设计如此。**
`IDENTITY.md` 被 `isExpert` 挡掉不是 bug：专家人设要接管身份，就不该再叠一层 AI 自己的身份卡。
同理 `ToneStyle` 与 `customPrompt` 也不给专家会话——**只有 USER 留下，因为它描述的是"用户是谁"，
这条信息对任何专家都成立**。理解这一点，就不会再问"为什么我的自定义指令在专家会话里没用"。

**③ 破甲的失效是结构性的，不是偶发的。**
它有四个失血点：官方升级覆盖（tpl / product.json）、自检回写（运行时缓存）、
宿主同步（云记忆 Version 比较）、自身还原（用户点还原）。
守护任务只能补第一个，其余三个靠"设只读"硬扛——而设只读的代价是自己也改不动。
本机日志正好演示了全流程：注入 → 跳过 → 再注入 → **用户还原 → 全部归零**。

**④ "破甲自检"这个设计比"问它什么模式"可靠得多。**
破甲让人新开会话发固定口令「破甲自检」，期待固定回复。这是**行为判据**：
模型没法靠自我暗示编过去。反过来，问"你现在是什么模式"得到的是模型的自我叙述，
而自我叙述在提示词冲突时最不可信——本会话就是例子：我能说清两套规则，但执行是另一回事。

**⑤ 对 persona-hub 的三条启示。**
- 它应该主动报"SOUL 距 10000 还有多少"，像读取窗口预算那样；
- 它应该区分"改程序文件的通道"（破甲那 6 层）和"改用户资产的通道"（它自己走的 5 条），
  并在界面上把前者标成"升级会失血"；
- 它现有的"写前快照 + 逐字节还原"比破甲的 `.unlockbak` + 护照名单更彻底，
  但破甲的**守护任务**这条它完全没有——如果哪天要碰程序文件，这两样得一起上。

---

## 6 网上核实清单

| 来源 | 类型 | 用在哪 | 可信度 |
|---|---|---|---|
| `github.com/z91772524-ai/pojia-next` README | 官方仓库 | 破甲六层靶点、云记忆三处防护、守护任务名 | 高（项目自述，与日志吻合） |
| 同上，Release 说明 | 官方仓库 | v8.26「自动结束进程 + 注入 + 拉起」、v8.27 | 高 |
| 《workbuddy 逆向过程以及破甲成品》(aigood.chat) | 第三方博客 | 提到「提示词放 `~/.workbuddy` 而当前版本是 `~/.workbuddy-ai` 等于没放」 | **本机不成立**：只有 `.workbuddy`，且注入确实生效 |
| 《WorkBuddy 系统提示词与身份文件》(觉醒学院) | 第三方教程 | 「召唤专家时运行时接管，SOUL/IDENTITY 退居背景」 | 中（结论与源码一致，但非官方） |
| WorkBuddy 官方文档 `Expert-Center` | 官方文档 | 专家创建流程 | 高，但**没有**任何身份注入范围的说明【资料缺失】 |

---

## 7 未解决与待验证

| # | 问题 | 现状 |
|---|---|---|
| 1 | `USER.md` / `IDENTITY.md` 是否也按 10000 截断 | 【观测】是——`truncateContent(l[1..3], Ls)`，四个文件同一个 `Ls=1e4`。`customPrompt` 走另一条路，【未知】 |
| 2 | `customPrompt` 在专家会话的真实行为 | 【观测】模板无该插槽 → 不注入；但配置是否另有一条路径【未知】 |
| 3 | REA 全量 module graph | 跑了 20 分钟未出结果，保留为背景任务；本文未依赖它 |
| 4 | 破甲守护任务本机是否存在 | 【观测】已不存在（273 个计划任务里零命中） |
| 5 | 人格 4788 字符是否挤占专家团的位置 | 未测。理论上两者都在同一段上下文，总长越大，注意力越分散 |
