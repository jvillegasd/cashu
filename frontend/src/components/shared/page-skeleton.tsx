export function TableSkeleton({ rows = 5 }: { rows?: number }) {
  return (
    <div className="bg-surface-container-lowest rounded-xl shadow-ambient overflow-hidden">
      <div className="h-12 bg-surface-container-low/30" />
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="h-16 bg-surface-container-low/10 animate-pulse"
          style={{ animationDelay: `${i * 100}ms` }}
        />
      ))}
    </div>
  );
}

export function QueryError({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div className="bg-surface-container-lowest rounded-xl shadow-ambient p-8 flex flex-col items-center gap-4 text-center">
      <div className="w-12 h-12 bg-error-container rounded-lg flex items-center justify-center">
        <span className="material-symbols-outlined text-error text-2xl">
          error
        </span>
      </div>
      <p className="text-on-surface-variant text-sm">{message}</p>
      {onRetry && (
        <button
          onClick={onRetry}
          className="px-4 py-2 bg-primary-container text-on-primary rounded-lg text-xs font-bold uppercase tracking-wider hover:opacity-95 transition-all"
        >
          Retry
        </button>
      )}
    </div>
  );
}
