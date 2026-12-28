export default function BrandMark({ className = 'h-5 w-5' }) {
  return (
    <svg
      viewBox="0 0 24 24"
      className={className}
      role="img"
      aria-label="Doxweld"
    >
      <rect
        x="1"
        y="1"
        width="22"
        height="22"
        rx="4"
        fill="var(--text-primary)"
      />
      <path
        d="M6.5 6h5c3.5 0 6 2.2 6 6s-2.5 6-6 6h-5V6Z"
        fill="var(--bg-canvas)"
      />
      <line
        x1="5"
        y1="19"
        x2="19"
        y2="5"
        stroke="var(--text-primary)"
        strokeWidth="2"
        strokeLinecap="butt"
      />
      <line
        x1="8.5"
        y1="9.5"
        x2="12"
        y2="9.5"
        stroke="var(--border)"
        strokeWidth="1.5"
      />
    </svg>
  )
}
