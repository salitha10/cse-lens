import { cn } from "@/lib/utils";

export type Verdict = "BUY" | "HOLD" | "SELL";
export type LabelStyle = "action" | "score";

/** docs/decisions.md #2: labels switch between action words and a softer score by config. */
const LABELS: Record<LabelStyle, Record<Verdict, string>> = {
  action: { BUY: "Buy", HOLD: "Hold", SELL: "Sell" },
  score: { BUY: "Positive", HOLD: "Neutral", SELL: "Negative" },
};

export function signalLabel(verdict: Verdict, style: LabelStyle = labelStyle()): string {
  return LABELS[style][verdict];
}

export function labelStyle(): LabelStyle {
  return process.env.NEXT_PUBLIC_SIGNAL_LABEL_STYLE === "score" ? "score" : "action";
}

export function SignalPill({ verdict, style }: { verdict: Verdict; style?: LabelStyle }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2 py-[3px] text-[0.72rem] font-semibold tracking-[0.05em] uppercase",
        "before:size-1.5 before:rounded-full before:bg-current before:content-['']",
        verdict === "BUY" && "bg-buy-soft text-buy",
        verdict === "HOLD" && "bg-hold-soft text-hold",
        verdict === "SELL" && "bg-sell-soft text-sell",
      )}
    >
      {signalLabel(verdict, style)}
    </span>
  );
}
