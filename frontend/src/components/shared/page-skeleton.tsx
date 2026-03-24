export function TableSkeleton({ rows = 5 }: { rows?: number }) {
  return (
    <div className="bg-surface-container-lowest rounded-xl shadow-ambient overflow-hidden">
      {/* Header */}
      <div className="h-12 bg-surface-container-low/30 flex items-center gap-6 px-6">
        {[14, 14, 22, 14, 16, 20].map((w, i) => (
          <div key={i} className="h-3 bg-surface-container-high/50 rounded" style={{ width: `${w}%` }} />
        ))}
      </div>
      {/* Rows */}
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="h-16 flex items-center gap-6 px-6 animate-pulse"
          style={{ animationDelay: `${i * 80}ms` }}
        >
          <div className="h-4 bg-surface-container-low rounded w-[14%]" />
          <div className="h-5 bg-surface-container-low rounded w-[10%]" />
          <div className="h-4 bg-surface-container-low rounded w-[18%]" />
          <div className="h-4 bg-surface-container-low rounded w-[10%]" />
          <div className="h-4 bg-surface-container-low rounded w-[12%]" />
          <div className="h-4 bg-surface-container-low rounded w-[14%]" />
        </div>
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
