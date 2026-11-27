# UI Layout, Navigation & Theme Components

## Overview
The `frontend/src/components` package provides shared layout, responsive navigation, and presentation components for the AI-OS application interface. It encapsulates role-aware desktop and mobile sidebar navigation, dynamic light/dark/auto theme management, and standard application footers.

## Interface
- `Footer(): JSX.Element` [Footer.tsx:Footer]
- `Sidebar(): JSX.Element` [Sidebar.tsx:Sidebar]
- `ThemeToggle(): JSX.Element` [ThemeToggle.tsx:ThemeToggle]

## Invariants
- Sidebar collapse persistence: reads and persists sidebar state to `localStorage` under key `'aios-sidebar-collapsed'` [Sidebar.tsx:Sidebar]
- Role-based navigation visibility:
  - Admin: displays `/admin/dashboard` (Students) and `/admin/teachers` (Teachers) [Sidebar.tsx:Sidebar]
  - Advisor: displays `/dashboard` and `/portal` [Sidebar.tsx:Sidebar]
  - Student: displays `/dashboard`, `/tasks`, `/resources`, `/peers`, `/chat`, `/forum`, `/competitions`, and `/simulator` [Sidebar.tsx:Sidebar]
- Mobile navigation bar: renders fixed bottom navigation (`<nav aria-label="Student navigation">`) on viewport width `< lg` specifically when `user.role === 'student'` [Sidebar.tsx:Sidebar]
- Theme mode cycle: cycles sequentially across `light` -> `dark` -> `auto` -> `light`; automatically syncs with system media query `(prefers-color-scheme: dark)` when in `auto` mode [ThemeToggle.tsx:ThemeToggle]

## Side Effects
- Storage mutation: writes and reads `localStorage` keys `'aios-sidebar-collapsed'` and `'theme'` [Sidebar.tsx:Sidebar, ThemeToggle.tsx:ThemeToggle]
- DOM mutation: modifies `document.documentElement` class list (`light`/`dark`), `data-theme` attribute, and `style.colorScheme` [ThemeToggle.tsx:ThemeToggle]
- Event listeners: registers and disposes `change` event listener on `window.matchMedia('(prefers-color-scheme: dark)')` [ThemeToggle.tsx:ThemeToggle]

## Verification
- Run: `vitest run`
