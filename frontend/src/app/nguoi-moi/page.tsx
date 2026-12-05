import type { Metadata } from "next";
import { NewUser } from "./new-user";

export const metadata: Metadata = { title: "Thử với nghệ sĩ bạn thích" };

export default function Page() {
  return <NewUser />;
}
