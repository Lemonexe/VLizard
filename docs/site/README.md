# Documentation website

The Markdown files in `docs/user/` are the source for the user documentation.
The build converts Markdown links to HTML links, preserves heading anchors, copies
images, and prepares inline and fenced LaTeX for browser rendering with KaTeX.
Styles and KaTeX (including its fonts) load from versioned CDN URLs.

## Local build

Use Node.js 26 via nvm. The local `.nvmrc` is symlinked to
`appUI/.nvmrc`, so the app and documentation build use the same version:

```sh
cd docs/site
nvm i && nvm use
npm ci
npm run build
```

Open `dist/index.html` in a browser. Internet access is needed for CDN assets.
Generated files and installed dependencies are ignored by Git.
To add a page to the site, add its filename and navigation label to `pages` in
`build.js`.

## GitHub Pages

In the **VLizard** repository, [GitHub Actions](../../.github/workflows/pages.yml) are configured to deploy to `lemonexe.github.io/VLizard`.

