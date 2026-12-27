/** A message on its way: two lines on a small card. */
export function Letter({ className = "" }: { className?: string }) {
  return (
    <div className={`flex w-14 flex-col gap-1.5 rounded-xl rounded-bl-sm bg-sky p-2.5 ${className}`}>
      <span className="h-1.5 rounded-full bg-blue" />
      <span className="h-1.5 w-2/3 rounded-full bg-blue/50" />
    </div>
  );
}
