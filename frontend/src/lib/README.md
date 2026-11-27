# Client API Client, Authentication Store & Query Hooks

## Overview
The `frontend/src/lib` package serves as the core client networking, state persistence, and data caching layer for the AI-OS frontend application. It encapsulates an Axios client with automated authentication header injection, a Zustand store managing local session persistence, and TanStack Query hooks managing server state and cache invalidation.

## Interface
- **Axios HTTP Client**: `api` instance configured with base URL and interceptors [api.ts:api]
- **Session State**: `useAuthStore`, `UserRole`, `AuthUser` [auth.ts]
- **API Fetchers & Mutations**: `fetchDashboardSummary`, `fetchRiskProfile`, `postWhatIf`, `fetchPeerMatches`, `fetchQuizzes`, `submitQuiz`, `createAssignment`, `uploadStudyResource`, `searchStudyResources`, `importYouTubeStudyResource` [api.ts]
- **TanStack Query Hooks**: `useDashboardSummary`, `useRiskProfile`, `useWhatIfMutation`, `useForumPosts`, `useQuizzes`, `useSubmitQuiz`, `usePeerMatches`, `useAttendance`, `useAssignments`, `useSemanticStudySearch` [hooks.ts]

## Invariants
- Dynamic authentication headers: Axios request interceptor injects `X-User-Role` and `X-User-Id` only when an active user is present in `useAuthStore` [api.ts:api.interceptors.request.use]
- Query gating: entity queries (`useRiskProfile`, `useForumPost`, `useQuiz`, `useMessages`, `useMyAssignmentSubmission`) are enabled only when the target entity ID is non-null [hooks.ts]
- Semantic search min-length: `useSemanticStudySearch` is enabled only when search query trimmed is >= 2 characters [hooks.ts:useSemanticStudySearch]
- Filter parameter handling: `active_only` is appended only when flag is true, and study resource search `subject` parameter is omitted when set to `'all'` [api.ts:fetchQuizzes, api.ts:searchStudyResources]

## Side Effects
- LocalStorage persistence: stores authentication tokens and user credentials under key `'aios-auth'` [auth.ts:useAuthStore]
- Network requests: dispatches HTTP GET, POST, PATCH, and DELETE calls across `/api/v1/*` endpoints [api.ts]
- Cache invalidations: triggers TanStack Query cache key invalidations on successful API mutations [hooks.ts]

## Verification
- Run: `vitest run`
