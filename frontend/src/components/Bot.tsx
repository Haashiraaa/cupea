const EYE = "#7FE3FF";

function Head() {
  return (
    <>
      <path d="M200 66V42" stroke="#fff" strokeWidth="9" strokeLinecap="round" />
      <circle cx="200" cy="36" r="13" fill={EYE} className="bot-light" />
      <rect x="124" y="62" width="152" height="100" rx="50" fill="#fff" />
      <rect x="146" y="84" width="108" height="54" rx="27" fill="#07123A" />
      <g className="bot-look">
        <rect x="170" y="98" width="14" height="26" rx="7" fill={EYE} className="bot-eye" />
        <rect x="216" y="98" width="14" height="26" rx="7" fill={EYE} className="bot-eye" />
      </g>
    </>
  );
}

/** The whole bot, for places inside the app. The logo is docs/logo/. */
export function Bot({ className = "", asleep = false }: { className?: string; asleep?: boolean }) {
  return (
    <svg aria-hidden viewBox="50 18 300 366" className={`overflow-visible ${asleep ? "bot-asleep" : "bot-awake"} ${className}`}>
      <g fill="#C9D7FF">
        <ellipse cx="156" cy="356" rx="38" ry="22" />
        <ellipse cx="244" cy="356" rx="38" ry="22" />
        <g className="bot-arm"><ellipse cx="86" cy="232" rx="30" ry="66" transform="rotate(22 86 232)" /></g>
        <g className="bot-wave"><ellipse cx="314" cy="232" rx="30" ry="66" transform="rotate(-22 314 232)" /></g>
      </g>
      <path d="M200 134C278 134 306 202 306 258C306 326 260 356 200 356C140 356 94 326 94 258C94 202 122 134 200 134Z" fill="#fff" />
      <g className="bot-head">
        <Head />
        <path d="M150 160Q200 178 250 160" stroke="#C9D7FF" strokeWidth="8" strokeLinecap="round" fill="none" />
      </g>
      <circle cx="200" cy="258" r="46" fill="#1B4DDB" />
      <path d="M200 237V279M183.200 262.200L200 279L216.800 262.200" fill="none" stroke="#fff" strokeWidth="11" strokeLinecap="round" strokeLinejoin="round" className="bot-arrow" />
    </svg>
  );
}

/**
 * Only its head, looking over the edge of a sheet with its paws on it. It follows what is typed, and
 * covers its eyes for a password. `at` is how far along the text is, from 0 to 1.
 */
export function PeekingBot({ hides, at }: { hides: boolean; at: number }) {
  return (
    <svg aria-hidden viewBox="110 22 180 130" className={`peek block w-full overflow-visible ${hides ? "peek-hides" : ""}`} style={{ "--at": at } as React.CSSProperties}>
      <clipPath id="edge"><rect x="90" y="-40" width="220" height="192" /></clipPath>
      <g clipPath="url(#edge)"><g className="peek-up"><g className="peek-head"><Head /></g></g></g>
      <g fill="#C9D7FF" className="peek-paws">
        <rect x="128" y="138" width="32" height="32" rx="16" className="peek-paw" />
        <rect x="240" y="138" width="32" height="32" rx="16" className="peek-paw peek-paw-right" />
      </g>
    </svg>
  );
}
