interface PredictionBadgeProps {
  status: "healthy" | "warning" | "critical";
  confidence: number;
}

const statusConfig = {
  healthy: {
    label: "Healthy",
    bg: "bg-status-healthy/15",
    text: "text-status-healthy",
    dot: "bg-status-healthy",
  },
  warning: {
    label: "Warning",
    bg: "bg-status-warning/15",
    text: "text-status-warning",
    dot: "bg-status-warning",
  },
  critical: {
    label: "Critical",
    bg: "bg-status-critical/15",
    text: "text-status-critical",
    dot: "bg-status-critical",
  },
};

export default function PredictionBadge({
  status,
  confidence,
}: PredictionBadgeProps) {
  const config = statusConfig[status];

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-sm font-medium ${config.bg} ${config.text}`}
    >
      <span className={`h-2 w-2 rounded-full ${config.dot}`} />
      {config.label}
      <span className="opacity-70">{Math.round(confidence * 100)}%</span>
    </span>
  );
}
