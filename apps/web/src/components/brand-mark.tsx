export function BrandMark({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 28 28" aria-hidden="true">
      <path d="M14 2 25 9v10L14 26 3 19V9z" fill="var(--accent)" />
      <path
        d="M14 2v24M3 9l22 10M25 9 3 19"
        stroke="var(--surface)"
        strokeWidth="1.2"
        opacity=".55"
        fill="none"
      />
    </svg>
  );
}
