export function fmtMoney(v: number): string {
  return `$${Math.round(v).toLocaleString()}`;
}

export function fmtPct(v: number, signed = true): string {
  const sign = signed && v > 0 ? "+" : "";
  return `${sign}${v.toFixed(1)}%`;
}

export function fmtPctNoSign(v: number): string {
  return `${v.toFixed(1)}%`;
}