import type { Metadata } from "next";
import { ExistingUser } from "./nguoi-dung/existing-user";

export const metadata: Metadata = { title: "Gợi ý khớp bao nhiêu?" };

export default function Home() {
  return <ExistingUser view="audit" />;
}
