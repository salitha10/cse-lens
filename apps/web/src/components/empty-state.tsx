export function EmptyState({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <div className="rounded-panel border border-dashed border-line bg-surface p-6 text-center">
      <h2 className="text-base font-semibold">{title}</h2>
      {children ? <p className="mt-1 text-muted">{children}</p> : null}
    </div>
  );
}
