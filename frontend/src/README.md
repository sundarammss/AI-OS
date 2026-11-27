# Frontend Source Application Kernel

## Overview
The `frontend/src` package serves as the primary TypeScript application root for the AI-OS user interface. It creates and configures the TanStack Router instance with intent preloading and scroll restoration, binds the code-generated route tree, imports global stylesheet variables, and organizes modular subsystems for client state, UI layout, and view controllers.

## Interface
- **Router Configuration**: `getRouter()` [router.tsx:getRouter]
- **Generated Route Tree**: `routeTree` [routeTree.gen.ts:routeTree]
- **Subdirectories**:
  - [Components](./components/README.md) - Navigation sidebars, theme toggles, and application footers
  - [Lib](./lib/README.md) - Axios client configuration, Zustand authentication store, and React Query data hooks
  - [Routes](./routes/README.md) - Page view controllers, layout shells, and administrative dashboards

## Invariants
- Route preloading policy: routes configure preloading on `'intent'` with `defaultPreloadStaleTime: 0` for latency-free page transitions [router.tsx:getRouter]
- Navigation state: scroll restoration is enabled by default across route transitions [router.tsx:getRouter]
- Module augmentation: registers `ReturnType<typeof getRouter>` on `@tanstack/react-router` to guarantee type-safe link and navigation targets [router.tsx]

## Side Effects
- Browser navigation lifecycle: manages route transitions, history push/pop, and view mounting [router.tsx]

## Verification
- Run: `vitest run`
