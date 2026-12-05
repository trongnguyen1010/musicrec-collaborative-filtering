import type { Metadata } from "next";
import { ExistingUser } from "./existing-user";

export const metadata: Metadata = { title: "M1 thay đổi gì?" };

export default function Page() {
  return <ExistingUser view="compare" />;
}
