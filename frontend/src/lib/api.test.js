import { API, formatApiErrorDetail } from "./api";

describe("api utilities", () => {
  test("API defaults to a valid non-undefined URL", () => {
    expect(API).toMatch(/^https?:\/\/.+\/api$/);
    expect(API).not.toContain("undefined");
  });

  test("formatApiErrorDetail handles strings, arrays, objects, and nullish values", () => {
    expect(formatApiErrorDetail(null)).toBe("Something went wrong. Please try again.");
    expect(formatApiErrorDetail(undefined)).toBe("Something went wrong. Please try again.");
    expect(formatApiErrorDetail("Not enough credits.")).toBe("Not enough credits.");
    expect(
      formatApiErrorDetail([
        { msg: "Field required" },
        { msg: "Value must be at least 3 characters" },
      ])
    ).toBe("Field required Value must be at least 3 characters");
    expect(formatApiErrorDetail({ msg: "Invalid token" })).toBe("Invalid token");
    expect(formatApiErrorDetail(404)).toBe("404");
  });
});
