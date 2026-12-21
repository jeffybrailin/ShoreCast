"use client";

import { useRouter } from "next/navigation";
import { endSession } from "@/lib/session";

export default function LogoutButton() {
  const router = useRouter();
  return (
    <button
      type="button"
      onClick={async () => {
        await endSession();
        router.push("/dashboard");
      }}
      className="text-xs font-semibold px-3 py-1.5 rounded-xl"
      style={{ background: "var(--c-hover)", color: "var(--c-muted)" }}
    >
      Log out
    </button>
  );
}
