import { cp, mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import MarkdownIt from 'markdown-it';
import GithubSlugger from 'github-slugger';

const root = path.dirname(fileURLToPath(import.meta.url));
const source = path.resolve(root, '../user');
const output = path.join(root, 'dist');
const repository = 'https://github.com/Lemonexe/VLizard';
const pages = [
  ['manual.md', 'User manual'],
  ['tests.md', 'Overview of tests'],
  ['test_theory.md', 'Test theory'],
  ['ps_models.md', 'Vapor pressure models'],
  ['VLE_models.md', 'VLE models'],
  ['references.md', 'References'],
  ['bug_tracking.md', 'Bug tracking'],
];
const pageUrl = (name) => name === 'manual.md' ? 'index.html' : name.replace(/\.md$/, '.html');
const md = new MarkdownIt({ linkify: true });
const escape = md.utils.escapeHtml;

// Protect LaTeX from Markdown's escaping and emphasis rules. KaTeX runs in the browser.
md.inline.ruler.before('escape', 'math', (state, silent) => {
  const start = state.pos;
  if (state.src[start] !== '$') return false;
  const delimiter = state.src.startsWith('$$', start) ? '$$' : '$';
  let end = start + delimiter.length;
  while ((end = state.src.indexOf(delimiter, end)) !== -1) {
    if (state.src[end - 1] !== '\\') break;
    end += delimiter.length;
  }
  if (end === -1 || end === start + delimiter.length) return false;
  if (!silent) {
    const token = state.push('math', '', 0);
    token.content = state.src.slice(start + delimiter.length, end);
    token.meta = { display: delimiter === '$$' };
  }
  state.pos = end + delimiter.length;
  return true;
});
md.renderer.rules.math = (tokens, index) =>
  `<span class="math" data-display="${tokens[index].meta.display}">${escape(tokens[index].content)}</span>`;
const fence = md.renderer.rules.fence;
md.renderer.rules.fence = (tokens, index, options, env, renderer) =>
  tokens[index].info.trim() === 'math'
    ? `<div class="math" data-display="true">${escape(tokens[index].content)}</div>\n`
    : fence(tokens, index, options, env, renderer);

// Keep existing GitHub fragment links and Markdown cross-links working in HTML.
md.core.ruler.after('inline', 'site-links', (state) => {
  const slugger = new GithubSlugger();
  for (let i = 0; i < state.tokens.length; i++) {
    const token = state.tokens[i];
    if (token.type === 'heading_open') {
      token.attrSet('id', slugger.slug(state.tokens[i + 1].content));
    }
    for (const child of token.children ?? []) {
      if (child.type !== 'link_open') continue;
      const href = child.attrGet('href');
      if (!href || /^(?:[a-z][a-z\d+.-]*:|\/\/|#)/i.test(href)) continue;
      if (href.startsWith('../')) {
        const target = path.posix.normalize(`docs/user/${href}`);
        child.attrSet('href', `${repository}/blob/master/${target}`);
      } else {
        const match = href.match(/^([^?#]+\.md)(.*)$/);
        if (match) child.attrSet('href', pageUrl(match[1]) + match[2]);
      }
    }
  }
});

await mkdir(output, { recursive: true });
for (const entry of await readdir(source, { withFileTypes: true })) {
  if (!entry.name.endsWith('.md')) {
    await cp(path.join(source, entry.name), path.join(output, entry.name), { recursive: true });
  }
}
for (const [name, title] of pages) {
  const content = md.render(await readFile(path.join(source, name), 'utf8'));
  const navigation = pages.map(([file, label]) =>
    `<a href="${pageUrl(file)}"${file === name ? ' aria-current="page"' : ''}>${escape(label)}</a>`
  ).join('\n');
  const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${escape(title)} · VLizard</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/water.css@2.1.1/out/light.min.css">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.19.1/dist/katex.min.css" integrity="sha384-WwGtaC6ywCHxA5cstpj/3+xIZvTez8dq2IcBQaXRkenHZ7FVVq1ZROtURwfbtTlG" crossorigin="anonymous">
  <style>
    body { max-width: 1100px; padding: 1rem; }
    .layout { display: grid; grid-template-columns: 190px minmax(0, 1fr); gap: 2rem; }
    nav { position: sticky; top: 1rem; align-self: start; }
    nav a { display: block; padding: .4rem 0; }
    nav a[aria-current] { font-weight: bold; }
    main { min-width: 0; }
    main > :first-child { margin-top: 0; }
    .math[data-display="true"] { overflow-x: auto; }
    .math[data-display="true"] .katex-display { margin: 1rem 0; }
    table { display: block; overflow-x: auto; }
    footer { margin-top: 2rem; }
    @media (max-width: 700px) {
      .layout { grid-template-columns: 1fr; gap: 1rem; }
      nav { position: static; }
      nav a { display: inline-block; margin-right: 1rem; }
    }
  </style>
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.19.1/dist/katex.min.js" integrity="sha384-a1WQdjRj162i159OYq041X6I4K8NenkrI09LlPmiHg0YOb7CR+wJOraXwK9abpnE" crossorigin="anonymous"></script>
  <script defer src="math.js"></script>
</head>
<body>
  <header><h2><a href="index.html">VLizard documentation</a></h2></header>
  <div class="layout">
    <nav aria-label="Documentation">${navigation}</nav>
    <main>${content}</main>
  </div>
  <footer><a href="${repository}/blob/master/docs/user/${name}">View source on GitHub</a></footer>
</body>
</html>
`;
  await writeFile(path.join(output, pageUrl(name)), html);
}
await cp(path.join(root, 'math.js'), path.join(output, 'math.js'));
await writeFile(path.join(output, '.nojekyll'), '');
console.log(`Built ${pages.length} documentation pages in ${output}`);
