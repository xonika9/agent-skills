import { describe, expect, it } from "vitest";
import { app, publicOrigin } from "../test/app";
import { createApp } from "./app";
import type { Db } from "./shared/ctx";
import { silentLogger } from "./shared/log";

describe("health", () => {
  it("returns 200 when the database answers", async () => {
    const res = await app.request("/health");
    expect(res.status).toBe(200);
    expect(await res.json()).toEqual({ status: "ok" });
  });

  it("returns 503 when the database check fails", async () => {
    const brokenDb = {
      execute: async () => {
        throw new Error("db unreachable");
      },
    } as unknown as Db;
    const unhealthyApp = createApp({
      db: brokenDb,
      log: silentLogger,
      now: () => new Date("2026-01-01T00:00:00Z"),
      authenticate: async () => null,
      publicOrigin,
    });
    const res = await unhealthyApp.request("/health");
    expect(res.status).toBe(503);
    expect(await res.json()).toEqual({ status: "degraded" });
  });
});
