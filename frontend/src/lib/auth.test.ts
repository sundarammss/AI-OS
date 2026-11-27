import { describe, expect, it } from "vitest";

import { useAuthStore, type AuthUser } from "./auth";

describe("useAuthStore", () => {
  it("logs in and out while keeping the user shape intact", () => {
    const user: AuthUser = {
      id: 1,
      name: "Ada Lovelace",
      email: "ada@example.com",
      role: "student",
      cohort: "2026",
    };

    useAuthStore.getState().login(user);
    expect(useAuthStore.getState().user).toEqual(user);

    useAuthStore.getState().logout();
    expect(useAuthStore.getState().user).toBeNull();
  });
});
