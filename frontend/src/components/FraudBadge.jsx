export default function FraudBadge({ level, score }) {
  if (!level) return null;
  const icon = { low: "●", medium: "▲", high: "■" }[level] ?? "●";
  return (
    <span className={`badge fraud-${level}`} title="Deterministic rule-based score">
      {icon} Fraud risk: {level}
      {score !== undefined && ` (${score}/100)`}
    </span>
  );
}
