/**
 * 把内核（Python 后端）取到 kernel/ 下，随 app.asar 一起打包。
 *
 * 整合之后内核不再是「另一份软件」：它没有自己的版本号、没有自己的更新通道，
 * 安装目录里也不会单独躺一个 exe。这里只做一件事——把构建产物搬进外壳工程，
 * 由 electron-builder 打进 app.asar，运行时由 src/main.js 解出来起服务。
 *
 * 为什么不在这个项目里复制一份后端源码：后端（core/ + hub.py）已经有 5000 多行并带 337 项测试，
 * 复制一份立刻就会出现"两份会漂移的真源"。这里只取**已构建的产物**，
 * 后端怎么改仍然只有一个地方。
 *
 * 选哪个产物：按**修改时间**取最新的一份。早先按固定顺序取第一个，
 * 结果 dist/ 里那份旧构建一直挡在前面，打出来的包装的还是上一版内核
 * ——「安装包里 1.14.16、盘上是 1.14.18」就是这么来的。
 *
 * 取不到就直接失败，不静默跳过——没有内核的壳只是个空白窗口。
 */
import { copyFileSync, existsSync, mkdirSync, statSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '..');
const dest = join(root, 'kernel', 'persona-hub.exe');

const candidates = [
  process.env.PERSONA_BACKEND_SRC,
  resolve(root, '..', '.build', 'dist', 'persona-hub.exe'),
  resolve(root, '..', 'dist', 'persona-hub.exe'),
  resolve(root, '..', 'persona-hub.exe'),
].filter(Boolean);

const found = candidates
  .filter((p) => existsSync(p))
  .map((p) => ({ p, mtime: statSync(p).mtimeMs, size: statSync(p).size }))
  .sort((a, b) => b.mtime - a.mtime);

if (!found.length) {
  console.error('[fetch-kernel] 找不到内核产物，试过这些位置：');
  for (const p of candidates) console.error('  - ' + p);
  console.error('先在后端项目里构建：.build/venv/Scripts/pyinstaller .build/persona-hub.spec');
  process.exit(1);
}

const src = found[0].p;
mkdirSync(dirname(dest), { recursive: true });
copyFileSync(src, dest);
const size = statSync(dest).size;
console.log(`[fetch-kernel] ${src}`);
if (found.length > 1) {
  for (const f of found.slice(1)) {
    console.log(`               （跳过更旧的 ${f.p}  ${new Date(f.mtime).toISOString().slice(0, 16)}）`);
  }
}
console.log(`            -> ${dest}  (${(size / 1024 / 1024).toFixed(2)} MB, ${new Date(found[0].mtime).toISOString().slice(0, 16)})`);
