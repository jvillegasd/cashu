import Link from "next/link";

interface EmptyStateAction {
  label: string;
  onClick?: () => void;
  href?: string;
}

interface EmptyStateProps {
  icon: string;
  title: string;
  description: string;
  action?: EmptyStateAction;
  compact?: boolean;
}

export function EmptyState({
  icon,
  title,
  description,
  action,
  compact = false,
}: EmptyStateProps) {
  const actionButton = action && (
    action.href ? (
      <Link
        href={action.href}
        className="inline-flex items-center gap-2 px-5 py-2.5 bg-primary-container text-on-primary rounded-lg text-xs font-bold uppercase tracking-wider hover:opacity-95 active:scale-[0.98] transition-all shadow-ambient"
      >
        {action.label}
      </Link>
    ) : (
      <button
        onClick={action.onClick}
        className="inline-flex items-center gap-2 px-5 py-2.5 bg-primary-container text-on-primary rounded-lg text-xs font-bold uppercase tracking-wider hover:opacity-95 active:scale-[0.98] transition-all shadow-ambient"
      >
        {action.label}
      </button>
    )
  );

  if (compact) {
    return (
      <div className="flex flex-col items-center justify-center py-8 px-4 text-center" data-testid="empty-state">
        <span className="material-symbols-outlined text-3xl text-on-surface-variant/40 mb-3">
          {icon}
        </span>
        <p className="text-sm font-medium text-on-surface-variant mb-1">{title}</p>
        <p className="text-xs text-on-surface-variant/60 max-w-[240px]">{description}</p>
        {actionButton && <div className="mt-4">{actionButton}</div>}
      </div>
    );
  }

  return (
    <div
      className="bg-surface-container-lowest rounded-xl shadow-ambient flex flex-col items-center justify-center py-16 px-8 text-center"
      data-testid="empty-state"
    >
      <div className="w-16 h-16 bg-surface-container-low rounded-xl flex items-center justify-center mb-6">
        <span className="material-symbols-outlined text-3xl text-on-surface-variant/50">
          {icon}
        </span>
      </div>
      <h3 className="text-lg font-bold text-on-surface mb-2">{title}</h3>
      <p className="text-sm text-on-surface-variant max-w-sm mb-6">{description}</p>
      {actionButton}
    </div>
  );
}
