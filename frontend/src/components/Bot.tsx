/** The whole bot, for places inside the app. The logo is docs/logo/. */
export function Bot({ className }: { className?: string }) {
  return (
    <svg aria-hidden viewBox="50 18 300 366" className={className}>
      <path d="M200 66V42" stroke="#fff" strokeWidth="9" strokeLinecap="round" />
      <circle cx="200" cy="36" r="13" fill="#7FE3FF" />
      <g fill="#C9D7FF">
        <ellipse cx="156" cy="356" rx="38" ry="22" />
        <ellipse cx="244" cy="356" rx="38" ry="22" />
        <ellipse cx="86" cy="232" rx="30" ry="66" transform="rotate(22 86 232)" />
        <ellipse cx="314" cy="232" rx="30" ry="66" transform="rotate(-22 314 232)" />
      </g>
      <path d="M200 134C278 134 306 202 306 258C306 326 260 356 200 356C140 356 94 326 94 258C94 202 122 134 200 134Z" fill="#fff" />
      <rect x="124" y="62" width="152" height="100" rx="50" fill="#fff" />
      <path d="M150 160Q200 178 250 160" stroke="#C9D7FF" strokeWidth="8" strokeLinecap="round" fill="none" />
      <rect x="146" y="84" width="108" height="54" rx="27" fill="#07123A" />
      <rect x="170" y="98" width="14" height="26" rx="7" fill="#7FE3FF" />
      <rect x="216" y="98" width="14" height="26" rx="7" fill="#7FE3FF" />
      <circle cx="200" cy="258" r="46" fill="#1B4DDB" />
      <path d="M200 237V279M183.200 262.200L200 279L216.800 262.200" fill="none" stroke="#fff" strokeWidth="11" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
