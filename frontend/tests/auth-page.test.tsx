import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import AuthPage from "@/app/auth/page";

const authMock = vi.hoisted(() => ({
  signInWithPassword: vi.fn(),
  signUp: vi.fn(),
  resetPasswordForEmail: vi.fn(),
}));

vi.mock("@/lib/language", () => ({
  useLanguage: () => ({ t: (key: string) => key }),
}));

vi.mock("@/lib/supabase/auth-provider", () => ({
  useAuth: () => ({ enabled: true, user: null, loading: false }),
}));

vi.mock("@/lib/supabase/client", () => ({
  getSupabaseBrowserClient: () => ({ auth: authMock }),
}));

describe("Supabase account forms", () => {
  afterEach(() => {
    cleanup();
  });

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("requests email verification after successful signup", async () => {
    authMock.signUp.mockResolvedValue({ data: { session: null }, error: null });
    const user = userEvent.setup();
    render(<AuthPage />);

    await user.click(screen.getByRole("button", { name: "createAccount" }));
    await user.type(screen.getByLabelText("email"), "person@example.test");
    await user.type(screen.getByLabelText("password"), "a-secure-test-password");
    await user.click(screen.getByRole("button", { name: "createAccount" }));

    expect(await screen.findByRole("status")).toHaveTextContent("verificationSent");
    expect(authMock.signUp).toHaveBeenCalledWith(expect.objectContaining({
      email: "person@example.test",
      password: "a-secure-test-password",
    }));
  });

  it("sends a password-reset link to the auth callback", async () => {
    authMock.resetPasswordForEmail.mockResolvedValue({ data: {}, error: null });
    const user = userEvent.setup();
    render(<AuthPage />);

    await user.click(screen.getByRole("button", { name: "forgotPassword" }));
    await user.type(screen.getByLabelText("email"), "person@example.test");
    await user.click(screen.getByRole("button", { name: "sendResetLink" }));

    expect(await screen.findByRole("status")).toHaveTextContent("resetEmailSent");
    expect(authMock.resetPasswordForEmail).toHaveBeenCalledWith(
      "person@example.test",
      expect.objectContaining({ redirectTo: expect.stringContaining("/auth/callback?next=/auth/reset") }),
    );
  });
});
