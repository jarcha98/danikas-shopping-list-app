export default function Logo({ size = 32, className = "" }) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="wishlist-logo-bg" x1="4" y1="2" x2="28" y2="30">
          <stop offset="0%" stopColor="var(--logo-gradient-start)" />
          <stop offset="100%" stopColor="var(--logo-gradient-end)" />
        </linearGradient>
      </defs>
      <rect width="32" height="32" rx="8" fill="url(#wishlist-logo-bg)" />
      <path
        d="M10 9.5h12a1.5 1.5 0 0 1 1.5 1.5v14.5l-7.25-4.35L9 25.5V11a1.5 1.5 0 0 1 1.5-1.5Z"
        fill="#fff"
        fillOpacity="0.95"
        stroke="#fff"
        strokeWidth="0.5"
        strokeLinejoin="round"
      />
    </svg>
  );
}
