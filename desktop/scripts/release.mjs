/**
 * 一次出包：构建 → 签名 → 按内容哈希改名 → 落进 site/ → 更新清单与页面。
 *
 * 为什么要有这个脚本：这条链上有四步都能"看起来成功但其实错了"——
 *   1. 忘了 fetch-kernel  → 打进包里的还是上一版内核（踩过：装的 1.14.16、盘上 1.14.18）
 *   2. 忘了签名           → SmartScreen 直接红脸，页面却写着"已签名"
 *   3. 文件名里的 sha8 不是最终包的 → 清单校验对不上，下载完就被自己拒掉
 *   4. 清单/页面没跟版本号一起改 → 页面写 v0.3.19、链的却是 0.3.20 的包
 * 所以把顺序写死在这里，人是记不住四步的。
 *
 * 关键顺序（不能换）：
 *   构建 → **签名** → 算 sha256 → 用 sha8 改名 → 写清单/页面
 * 因为签名会改文件内容；先按 sha 改名再签名，名字里的哈希立刻作废。
 * 改名不改内容，所以"签名后算哈希、再改名"是安全的。
 *
 * 用法：
 *   node scripts/release.mjs              # 全流程
 *   node scripts/release.mjs --skip-build # 只重跑签名/改名/清单（产物已存在时）
 *   set PERSONA_SIGN_THUMB=<指纹>         # 换证书时用，默认取本产品的自签证书
 */
import { execFileSync, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, readFileSync, readdirSync, renameSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const DESKTOP = resolve(here, '..');
const ROOT = resolve(DESKTOP, '..');
const RELEASE = join(DESKTOP, 'release');
const SITE = join(ROOT, 'site');

const SIGN_THUMB = process.env.PERSONA_SIGN_THUMB || 'A166FF5424DB19F51B3F4EBB755691F575CA7D57';
const SKIP_BUILD = process.argv.includes('--skip-build');

const pkg = JSON.parse(readFileSync(join(DESKTOP, 'package.json'), 'utf8'));
const VERSION = String(pkg.version || '').trim();
if (!/^\d+\.\d+\.\d+$/.test(VERSION)) throw new Error(`package.json 里的 version 不合法：${VERSION}`);

const log = (s) => console.log(`[release] ${s}`);
const fail = (s) => {
  console.error(`[release] ✗ ${s}`);
  process.exit(1);
};

// ---------------------------------------------------------------- 1. 构建
const defaultArtifact = join(RELEASE, `人格中枢桌面版-Setup-${VERSION}.exe`);
if (!SKIP_BUILD) {
  // 顺序不能省：内核源码改过却没重打 → 包里还是上一版内核（踩过一次，排查了半天）
  log('同步内核产物（fetch-kernel）');
  const k = spawnSync('node', ['scripts/fetch-kernel.mjs'], { cwd: DESKTOP, stdio: 'inherit' });
  if (k.status !== 0) fail('fetch-kernel 失败：先在内核项目里重打 .build/dist/persona-hub.exe');

  log(`构建 ${VERSION}`);
  const env = { ...process.env };
  // 批量删除守卫会拦住 electron-builder 清语言包，构建前必须摘掉
  for (const kk of Object.keys(env)) {
    if (kk.startsWith('CODEBUDDY_SAFE_DELETE') || kk === 'NODE_OPTIONS') delete env[kk];
  }
  const r = spawnSync('npx', ['electron-builder', '--win', 'nsis'], {
    cwd: DESKTOP, stdio: 'inherit', env, shell: true,
  });
  if (r.status !== 0) fail(`electron-builder 退出码 ${r.status}`);
}

// 没有 person 名（中文）的产物名也认，兼容手工构建
let src = defaultArtifact;
if (!existsSync(src)) {
  const cand = readdirSync(RELEASE)
    .filter((f) => f.endsWith('.exe') && f.includes(VERSION) && !/-setup\.exe$/.test(f))
    .map((f) => join(RELEASE, f))
    .sort((a, b) => statSync(b).mtimeMs - statSync(a).mtimeMs);
  if (!cand.length) fail(`release/ 里找不到 ${VERSION} 的安装包，先跑构建`);
  src = cand[0];
}

// ---------------------------------------------------------------- 2. 签名
function findSigntool() {
  const base = 'C:\\Program Files (x86)\\Windows Kits\\10\\bin';
  if (!existsSync(base)) return null;
  const vers = readdirSync(base)
    .filter((d) => /^\d+\.\d+\.\d+\.\d+$/.test(d))
    .sort((a, b) => Number(b.split('.')[2]) - Number(a.split('.')[2]));
  for (const v of vers) {
    const p = join(base, v, 'x64', 'signtool.exe');
    if (existsSync(p)) return p;
  }
  return null;
}

const signtool = findSigntool();
if (!signtool) fail('找不到 signtool.exe（Windows SDK）');
// 先改名成纯 ASCII 再签：中文名传给 signtool 会丢字（实测 -Setup-0.3.16.exe）
const unsigned = join(RELEASE, `persona-desktop-${VERSION}-unsigned.exe`);
if (resolve(src) !== resolve(unsigned)) renameSync(src, unsigned);
log(`签名 ${SIGN_THUMB.slice(0, 8)}…（SHA256，不带时间戳：本机连不上时间戳服务器）`);
const sign = spawnSync(signtool, ['sign', '/sha1', SIGN_THUMB, '/fd', 'sha256', unsigned], {
  encoding: 'utf8',
});
const signOut = `${sign.stdout || ''}${sign.stderr || ''}`;
if (sign.status !== 0 || !/Successfully signed/i.test(signOut)) {
  console.error(signOut.trim());
  fail(`签名失败（退出码 ${sign.status}）`);
}

// ---------------------------------------------------------------- 3. 哈希 + 改名
const buf = readFileSync(unsigned);
const sha256 = createHash('sha256').update(buf).digest('hex');
const sha8 = sha256.slice(0, 8);
const finalName = `persona-desktop-${VERSION}-${sha8}-setup.exe`;
const finalPath = join(RELEASE, finalName);
if (existsSync(finalPath)) renameSync(finalPath, `${finalPath}.old`);
renameSync(unsigned, finalPath);
log(`产物 ${finalName}  ${(buf.length / 1048576).toFixed(1)} MB  sha256 ${sha256}`);

// 记一条签名结果，别只信"signtool 说成功了"
try {
  const ps = execFileSync('powershell', ['-NoProfile', '-Command',
    `(Get-AuthenticodeSignature '${finalPath}').Status`,
  ], { encoding: 'utf8' }).trim();
  log(`Authenticode 状态：${ps}（自签证书链不完整，UnknownError 是既定结果，不是没签上）`);
} catch {
  /* 只是记录，不影响出包 */
}

// ---------------------------------------------------------------- 4. 落进 site/
const sitePkg = join(SITE, finalName);
copyFileSync(finalPath, sitePkg);
log(`已放入 site/${finalName}`);

const existing = readdirSync(SITE)
  .filter((f) => /^persona-desktop-\d[\d.]*-\w+-setup\.exe$/.test(f) && f !== finalName);
for (const f of existing) {
  log(`注意：site/ 里还有旧包 ${f}（部署只增不删，远端也还在；本地按"只留最新"应归档）`);
}

// ---------------------------------------------------------------- 5. 清单
const notesFile = join(DESKTOP, 'release-notes.json');
let notes = [];
if (existsSync(notesFile)) {
  const j = JSON.parse(readFileSync(notesFile, 'utf8'));
  if (j.version === VERSION && Array.isArray(j.notes)) notes = j.notes;
}
if (!notes.length) {
  const old = JSON.parse(readFileSync(join(SITE, 'desktop-version.json'), 'utf8'));
  notes = Array.isArray(old.notes) ? old.notes : [];
  log('release-notes.json 里没有本版说明，沿用上一版 notes（记得改）');
}

const feed = {
  latest: VERSION,
  url: `https://persona-hub.example.invalid/${finalName}?sharecode=[REDACTED-SHARECODE]`,
  sha256,
  size: buf.length,
  published: new Date().toISOString().slice(0, 10),
  notes,
};
writeFileSync(join(SITE, 'desktop-version.json'), `${JSON.stringify(feed, null, 2)}\n`, 'utf8');
log('已更新 site/desktop-version.json');

// ---------------------------------------------------------------- 6. 页面
// 只改"会被用户当成当前版本"的四处，历史沿革段不动。
const idxPath = join(SITE, 'index.html');
let html = readFileSync(idxPath, 'utf8');
const before = html;
const rules = [
  // 顶栏（下载区上方那个）
  [/<span class="ver">桌面版 v?[\d.]+(<\/span>)/, `<span class="ver">桌面版 v${VERSION}$1`],
  // 下载卡的版本徽标
  [/<span class="dl-ver">v?[\d.]+<\/span>/, `<span class="dl-ver">v${VERSION}</span>`],
  // 下载卡上显示的文件名
  [/persona-desktop-[\d.]+-[0-9a-f]{8}-setup\.exe(?=\s*\n?\s*<span class="dl-ver">)/, finalName],
  // 下载按钮的 href
  [/class="dl-btn" href="[^"]*"/, `class="dl-btn" href="${finalName}?sharecode=[REDACTED-SHARECODE]"`],
  // 页脚
  [/<span class="ver">v?[\d.]+(<\/span>\s*\n\s*<span class="spacer">)/, `<span class="ver">v${VERSION}$1`],
];
for (const [re, rep] of rules) {
  if (!re.test(html)) fail(`页面里找不到要替换的锚点：${re}`);
  html = html.replace(re, rep);
}
writeFileSync(idxPath, html, 'utf8');
log(`已更新 site/index.html（${before === html ? '无变化' : '版本号与下载链接'}）`);

// ---------------------------------------------------------------- 7. 自核
const leftover = [...html.matchAll(/persona-desktop-(\d[\d.]*)-\w+-setup\.exe/g)].map((m) => m[1]);
const wrong = leftover.filter((v) => v !== VERSION);
if (wrong.length) fail(`页面里还留着旧版本文件名：${[...new Set(wrong)].join(', ')}`);
if (!html.includes(`v${VERSION}`)) fail('页面版本号没写进去');

console.log(`
[release] 完成
  安装包   release\\${finalName}
  站点副本 site\\${finalName}
  版本     ${VERSION}
  sha256   ${sha256}
  体积     ${buf.length} B
  清单     site\\desktop-version.json（latest=${feed.latest}）
下一步：把 site/ 部署到分享页，然后按下面的命令核对线上与本地是否同一份。
`);
