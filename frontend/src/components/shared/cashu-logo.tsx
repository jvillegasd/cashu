"use client";

import { cn } from "@/lib/utils";

interface CashuLogoProps {
  size?: number;
  className?: string;
}

export function CashuLogo({ size = 24, className }: CashuLogoProps) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 512 512"
      fill="none"
      width={size}
      height={size}
      className={cn("shrink-0", className)}
    >
      <rect width="512" height="512" rx="112" fill="#0F172A" />
      <path
        d="M310 128a148 148 0 1 0 0 256"
        stroke="#6ffbbe"
        strokeWidth="56"
        strokeLinecap="round"
        fill="none"
      />
      <path
        d="M240 310 L290 250 L340 270 L400 190"
        stroke="white"
        strokeWidth="36"
        strokeLinecap="round"
        strokeLinejoin="round"
        fill="none"
        opacity="0.9"
      />
    </svg>
  );
}
