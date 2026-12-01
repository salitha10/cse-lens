import Link from "next/link";

import { EmptyState } from "@/components/empty-state";

export default function NotFound() {
  return (
    <EmptyState title="Not found">
      We could not find that page or company. <Link href="/screener" className="text-accent">Search companies</Link>
    </EmptyState>
  );
}
