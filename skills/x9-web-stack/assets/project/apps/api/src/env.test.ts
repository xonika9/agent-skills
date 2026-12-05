import { describe, expect, it } from "vitest";
import { loadEnv } from "./env";

describe("loadEnv", () => {
  it("treats empty strings as unset for defaulted fields", () => {
    const env = loadEnv({
      DATABASE_URL: "postgres://user:pass@localhost:5432/app",
      PUBLIC_ORIGIN: "https://app.example.com",
      PORT: "",
    });
    expect(env.PORT).toBe(3000);
  });

  it("rejects empty strings for required fields", () => {
    expect(() =>
      loadEnv({
        DATABASE_URL: "",
        PUBLIC_ORIGIN: "https://app.example.com",
      }),
    ).toThrow();
  });
});
