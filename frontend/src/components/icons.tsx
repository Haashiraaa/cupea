import type { ReactNode } from "react";

function Icon({ size = 22, width = 2, children }: { size?: number; width?: number; children: ReactNode }) {
  return (
    <svg aria-hidden width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={width}
      strokeLinecap="round" strokeLinejoin="round" className="flex-none">
      {children}
    </svg>
  );
}

export const UserIcon = () => <Icon><circle cx="12" cy="8" r="4" /><path d="M4 21c0-4 3.6-6.5 8-6.5s8 2.5 8 6.5" /></Icon>;
export const BackIcon = () => <Icon><path d="M15 5l-7 7 7 7" /></Icon>;
export const CheckIcon = () => <Icon size={24} width={2.5}><path d="M5 12.5l4.5 4.5L19 7.5" /></Icon>;
export const LockIcon = () => <Icon><rect x="5" y="11" width="14" height="9" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></Icon>;
export const FindIcon = () => <Icon size={20}><circle cx="11" cy="11" r="6.5" /><path d="M16 16l4 4" /></Icon>;
export const DownIcon = () => <Icon size={34} width={2.5}><path d="M12 4v16M5 13l7 7 7-7" /></Icon>;
