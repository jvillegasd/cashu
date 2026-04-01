interface PageHeaderProps {
  title: React.ReactNode;
  subtitle?: React.ReactNode;
  actions?: React.ReactNode;
}

export function PageHeader({ title, subtitle, actions }: PageHeaderProps) {
  return (
    <div className="mb-10 flex items-end justify-between">
      <div>
        <h1 className="text-4xl md:text-5xl font-extrabold tracking-tighter text-on-surface">
          {title}
        </h1>
        {subtitle && (
          <div className="text-on-surface-variant font-medium text-sm uppercase tracking-widest mt-1">
            {subtitle}
          </div>
        )}
      </div>
      {actions && <div className="flex items-center gap-3">{actions}</div>}
    </div>
  );
}
