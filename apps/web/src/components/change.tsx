import { direction, formatPct } from "@/lib/format";
import { cn } from "@/lib/utils";

/** A percentage move, coloured up/down. Colour is never the only signal: the sign is always shown. */
export function Change({ value, className }: { value: string | number | null | undefined; className?: string }) {
  const dir = direction(value);
  return (
    <span
      data-direction={dir}
      className={cn(
        "num",
        dir === "up" && "text-up",
        dir === "down" && "text-down",
        dir === "flat" && "text-muted",
        className,
      )}
    >
      {formatPct(value)}
    </span>
  );
}
