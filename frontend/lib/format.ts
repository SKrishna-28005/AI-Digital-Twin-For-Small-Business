export function fmtMoney(v: number): string {
  if (v == null || typeof v !== 'number' || isNaN(v)) return "$0";
  return `$${Math.round(v).toLocaleString()}`;
}

export function fmtPct(v: number, signed = true): string {
  if (v == null || typeof v !== 'number' || isNaN(v)) return "0.0%";
  const sign = signed && v > 0 ? "+" : "";
  return `${sign}${v.toFixed(1)}%`;
}

export function fmtPctNoSign(v: number): string {
  if (v == null || typeof v !== 'number' || isNaN(v)) return "0.0%";
  return `${v.toFixed(1)}%`;
}