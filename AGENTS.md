# Agent instructions

VLizard is a desktop toolbox for vapor–liquid equilibrium (VLE) data analysis.
The repository has three development environments, each with its own dependencies
and commands. Run commands from the directory indicated below.

Read and follow the shared [conventions](docs/conventions.md) before changing
code: they define terminology, mathematical naming, units, chart styles, and data
formats.

## appPy — scientific core, backend, and CLI

- Owns thermodynamic consistency tests, activity-coefficient and vapor-pressure
  models, nonlinear regression, analysis results and plots, and persistence of
  user data and cached results. Put scientific calculations here.
- Exposes the core through a Flask HTTP API for the desktop app and a development
  CLI in `appPy/cli/` (some CLI commands may be outdated).
- Technical entrypoint: [appPy/pyproject.toml](appPy/pyproject.toml) declares
  dependencies and taskipy commands; `uv.lock` locks dependencies and
  `.python-version` pins Python. Use uv-managed Python and `uv run`.
- Server entrypoints: `appPy/serve.py` (Waitress) and `appPy/serve_dev.py`
  (Flask development server), with the Flask app in `appPy/src/api/app.py`.
  API request examples are in [http/](http/).
- Setup, builds, and CLI examples: [docs/appPy.md](docs/appPy.md).

From `appPy/`:

```sh
uv sync --locked
uv run task dev       # hot reload, port 37137
uv run task test      # pytest
uv run task lint      # pylint
uv run task prettier  # YAPF; rewrites src/ and cli/
uv run task validate  # YAPF check, pylint, and pytest
```

Use `uv run task start` for the production server. Build the backend executable
with `uv run pyinstaller --onefile --name VLizard_server serve.py` before building
the desktop installer.

## appUI — desktop interface and Electron shell

- TypeScript, React, MUI, Vite, and Electron. Owns screens, dialogs, spreadsheets,
  user input validation, API calls, result presentation, and display/input unit
  conversions. The backend assumes valid systems and datasets; enforce those
  requirements in the UI. Keep scientific algorithms in appPy.
- `appUI/src/main.tsx` starts the React renderer; `appUI/electron/main.ts` and
  `preload.ts` provide the desktop shell and bridge. Electron also manages the
  packaged backend as a child process.
- Technical entrypoint: [appUI/package.json](appUI/package.json) declares scripts
  and dependencies; `package-lock.json` locks them and `.nvmrc` selects Node.
- Setup and platform-specific builds: [docs/appUI.md](docs/appUI.md).

From `appUI/`:

```sh
nvm i && nvm use
npm ci
npm start             # start appPy separately first
npm run tsc           # TypeScript check
npm run lint          # ESLint, no warnings allowed
npm run test          # Vitest, single run
npm run prettier      # rewrites source and Electron files
```

`npm run validate` runs typechecking, formatting checks, ESLint, and Vitest in
sequence without rewriting source files. Run the Playwright workflow with
`npm run test:e2e`. `npm run build` builds the desktop installer after the
backend executable is built.

For changes spanning the API, update both Python responses and TypeScript API
types/callers. Validate each affected environment with the commands above.

## docs/site — documentation tooling

Independent Node project: [docs/site/package.json](docs/site/package.json) and
`build.js` turn `docs/user/` Markdown into the static manual in `docs/site/dist/`.
From `docs/site/`, run `nvm i && nvm use`, `npm ci`, and `npm run build` to validate
documentation changes. Add new pages to `pages` in `build.js`; do not edit generated
output. See [docs/site/README.md](docs/site/README.md) for details.
