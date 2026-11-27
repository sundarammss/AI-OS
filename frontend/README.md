# Frontend Web Application

## Overview
The `frontend` package contains the client-side single page application (SPA) and server-side rendering setup for the AI-OS platform. It is built using React 19, Vite, Tailwind CSS v4, and TanStack Start / TanStack Router.

## Getting Started

### Development
To run this application locally:
```bash
npm install
npm run dev
```

### Production Build
To build the application for production:
```bash
npm run build
```

### Testing
Run unit and integration tests with Vitest:
```bash
npm run test
```

## Interface
- **Vite Configuration**: `config: UserConfig` configuring devtools, tailwindcss, TanStack Start, and React plugins [vite.config.ts]
- **Subdirectories**:
  - [Src](./src/README.md) - Primary application root containing routes, components, and data libraries

## Invariants
- Path alias mapping: path aliases `#/*` and `@/*` map to `./src/*` resolved via `vite-tsconfig-paths` [vite.config.ts, tsconfig.json]
- Build plugin order: plugins strictly register `devtools()`, `tailwindcss()`, `tanstackStart()`, and `viteReact()` [vite.config.ts]
- Port binding: development server is configured to bind to port 3000 (`vite dev --port 3000`) [package.json]

## Side Effects
- Local dev server: listens for HTTP requests on port 3000 [package.json]
- Build asset output: generates static assets and production bundles in `dist/` [package.json]

## Verification
- Run: `vitest run`
