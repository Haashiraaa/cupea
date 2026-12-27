/** Whether `there` is a later release than `here`. Anything that is not like 1.2.3 is never newer. */
export function isNewer(there: string, here: string): boolean {
  const [a, b] = [there, here].map((v) => /^(\d+)\.(\d+)\.(\d+)$/.exec(v)?.slice(1).map(Number));
  if (!a || !b) return false;
  const at = a.findIndex((n, i) => n !== b[i]);
  return at >= 0 && a[at] > b[at];
}
