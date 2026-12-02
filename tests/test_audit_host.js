/* 「当前视角」隔离的三条判据：不发请求 / 带对 host / 换客户端清钉住。

   为什么单独一个文件：test_audit_ui.js 测的是"会话钉住"本身（旧行为，默认 WorkBuddy）；
   这里测的是新加的 adapter 维度。两者失败原因不同，混在一个退出码里会分不清是谁坏了。
   不联网、不写文件，DOM 用最小桩。 */
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const target = process.argv[2] || path.join(__dirname, '..', 'web', 'app.js');
const src = fs.readFileSync(target, 'utf8');

function el(id) {
  return {
    id: id || '', textContent: '', innerHTML: '', hidden: false, scrollTop: 0,
    value: '', checked: false, disabled: false, dataset: {}, style: {},
    children: [],
    classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
    appendChild(c) { this.children.push(c); return c; },
    removeChild() {}, remove() {}, focus() {}, blur() {}, click() {},
    setAttribute() {}, getAttribute() { return null; }, hasAttribute() { return false; },
    addEventListener() {}, removeEventListener() {},
    querySelector() { return null; }, querySelectorAll() { return []; },
    insertAdjacentHTML() {}, closest() { return null; },
  };
}

const registry = new Map();
const document = {
  getElementById(id) {
    if (!registry.has(id)) registry.set(id, el(id));
    return registry.get(id);
  },
  querySelector() { return null; },
  querySelectorAll() { return []; },
  createElement() { return el(); },
  body: el('body'),
  addEventListener() {},
  documentElement: el('html'),
};

const sandbox = {
  console,
  document,
  window: { addEventListener() {}, matchMedia: () => ({ matches: false, addEventListener() {} }) },
  location: { search: '', href: 'http://127.0.0.1/', reload() {} },
  URLSearchParams,
  navigator: { sendBeacon: () => true },
  localStorage: { getItem: () => null, setItem() {}, removeItem() {} },
  performance: { getEntriesByType: () => [] },
  setInterval: () => 0,
  clearInterval() {},
  setTimeout: () => 0,
  fetch: async () => ({ ok: true, status: 200, json: async () => ({ ok: true, data: {} }) }),
  alert() {}, confirm: () => true,
};
sandbox.globalThis = sandbox;
vm.createContext(sandbox);
vm.runInContext(src, sandbox, { filename: 'app.js' });

const results = [];
function check(name, cond, detail) {
  results.push({ name, cond: !!cond, detail: detail === undefined ? '' : String(detail) });
}
const run = (code) => vm.runInContext(code, sandbox, { filename: 'probe.js' });

const ADAPTERS = `[
  { id: "workbuddy", name: "WorkBuddy", detected: true, targets: [] },
  { id: "dsh", name: "DSH", detected: true, targets: [] }
]`;

(async () => {
  // —— 判据 1：没选客户端时不许偷偷统计别家
  run(`
    S.adapters = ${ADAPTERS};
    S.selAdapters = new Set();
    __asked = [];
    api = async (u) => { __asked.push(u); return {}; };
  `);
  await run('loadAudit(null)');
  check('未选客户端时不发统计请求', run('__asked.length') === 0, run('__asked.join(",")'));
  check(
    '未选客户端时给出提示而不是空白',
    /还不能做格式统计/.test(document.getElementById('audit-box').innerHTML),
  );

  // —— 判据 2：统计的 host 跟着视角走，且一次取够 3 个会话
  run(`
    S.selAdapters = new Set(["dsh"]);
    __asked = [];
    api = async (u) => { __asked.push(u); return { pinned: false, pin_missed: false, replies: 1,
      sessions: [{ name: "session-x", replies: 1, updated: "" }], metrics: [], advice: [], note: "", min_chars: 200 }; };
  `);
  await run('loadAudit(null)');
  check('请求带 host=dsh', /host=dsh/.test(run('__asked[0] || ""')), run('__asked[0]'));
  check('一次取 3 个会话（新会话没内容时不会看到 0 样本）',
    /sessions=3/.test(run('__asked[0] || ""')), run('__asked[0]'));

  // —— 判据 3：换客户端必须清掉上一家钉住的会话（两家会话名不同源）
  run(`
    S.auditPin = "wb-session.jsonl";
    S.auditHost = "workbuddy";
    S.selAdapters = new Set(["dsh"]);
    __asked = [];
    api = async (u) => { __asked.push(u); return { pinned: false, pin_missed: false, replies: 1,
      sessions: [{ name: "session-x", replies: 1, updated: "" }], metrics: [], advice: [], note: "", min_chars: 200 }; };
  `);
  await run('loadAudit(null)');
  check('换客户端后不再带上一家的 session 参数',
    !/wb-session/.test(run('__asked[0] || ""')), run('__asked[0]'));
  check('已切换的客户端名被记下来', run('S.auditHost') === 'dsh', run('S.auditHost'));

  // —— 判据 4：列表只渲染当前视角那一家（这是本次要修的核心症状）
  // 路径用 WB-MARK / DSH-MARK 当标志串：断言的是"哪家的卡片进了 DOM"，不是路径写得对不对。
  run(`
    S.selAdapters = new Set(["dsh"]);
    function mk(id, adapter, p) {
      return { id: id, adapter_id: adapter, kind: "self", source: "persona-hub",
        source_name: "人格中枢", adapter_name: adapter, path: p, scope: "file",
        persona_id: "p-" + id, state: "on", line_start: 1, line_end: 9, chars: 120,
        preview: "正文", severity: "info", evidence: "标记", toggleable: true,
        deletable: true, extra: {} };
    }
    S.injections = [mk("a1", "workbuddy", "WB-MARK"), mk("b1", "dsh", "DSH-MARK")];
    renderInjections();
  `);
  const drawn = document.getElementById('inj-list').children.map((c) => c.innerHTML).join('\n');
  check('列表画出当前客户端那一条', /DSH-MARK/.test(drawn));
  check('列表不再画出另一家的痕迹', !/WB-MARK/.test(drawn));
  check('顶栏统计只算当前这一家',
    /<span class="n">1<\/span>/.test(document.getElementById('scan-summary').innerHTML),
    document.getElementById('scan-summary').innerHTML.replace(/\s+/g, ' ').slice(0, 120));

  const bad = results.filter((r) => !r.cond);
  for (const r of results) console.log((r.cond ? '  ✓ ' : '  ✗ ') + r.name + (r.detail ? '  -> ' + r.detail : ''));
  console.log(`\n通过 ${results.length - bad.length} 项，失败 ${bad.length} 项`);
  process.exit(bad.length ? 1 : 0);
})();
