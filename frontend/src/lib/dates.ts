const MIN_AGE = 18; // the server checks it too

const two = (n: number) => String(n).padStart(2, "0");

/** The latest date of birth of somebody who is old enough, as YYYY-MM-DD. */
export function latestBirthday(today: Date): string {
  const year = today.getFullYear() - MIN_AGE;
  const leapDay = today.getMonth() === 1 && today.getDate() === 29 && new Date(year, 1, 29).getDate() !== 29;
  return `${year}-${two(today.getMonth() + 1)}-${leapDay ? "28" : two(today.getDate())}`;
}

/** How long ago, in the fewest words: "just now", "5 min ago", "3 h ago", "2 days ago". */
export function ago(then: Date, now: Date): string {
  const minutes = Math.floor((now.getTime() - then.getTime()) / 60_000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours} h ago`;
  const days = Math.floor(hours / 24);
  return days === 1 ? "yesterday" : `${days} days ago`;
}
