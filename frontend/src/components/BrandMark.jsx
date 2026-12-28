import { useId } from 'react'

export default function BrandMark({ className = 'h-9 w-9' }) {
  const uid = useId().replace(/:/g, '')
  const bgId = `dw-bg-${uid}`
  const seamId = `dw-seam-${uid}`
  const plateId = `dw-plate-${uid}`
  const glowId = `dw-glow-${uid}`

  return (
    <svg
      viewBox="0 0 64 64"
      className={className}
      role="img"
      aria-label="Doxweld"
    >
      <defs>
        <linearGradient id={bgId} x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#262934" />
          <stop offset="55%" stopColor="#161820" />
          <stop offset="100%" stopColor="#0f1116" />
        </linearGradient>
        <linearGradient id={seamId} x1="18" y1="48" x2="48" y2="14" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#d43b1f" />
          <stop offset="50%" stopColor="#ef5333" />
          <stop offset="100%" stopColor="#ff8854" />
        </linearGradient>
        <linearGradient id={plateId} x1="16" y1="12" x2="44" y2="52" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#ffffff" />
          <stop offset="100%" stopColor="#d9dde8" />
        </linearGradient>
        <radialGradient id={glowId} cx="34" cy="30" r="24" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#ff6b4a" stopOpacity="0.32" />
          <stop offset="100%" stopColor="#ff6b4a" stopOpacity="0" />
        </radialGradient>
      </defs>

      <rect x="2" y="2" width="60" height="60" rx="15" fill={`url(#${bgId})`} />
      <rect x="2" y="2" width="60" height="60" rx="15" fill={`url(#${glowId})`} />
      <rect
        x="2.75"
        y="2.75"
        width="58.5"
        height="58.5"
        rx="14.25"
        fill="none"
        stroke="rgba(255,255,255,0.14)"
        strokeWidth="1.5"
      />

      <path
        d="M17 15h11.5c9.8 0 16.5 5.9 16.5 17 0 11.1-6.7 17-16.5 17H17a2 2 0 0 1-2-2V17a2 2 0 0 1 2-2Z"
        fill="#2b2f3c"
        fillOpacity="0.9"
      />

      <path
        d="M18 16h10.2c4.4 0 8.1 1.3 10.7 3.8L18 42.4V16Z"
        fill={`url(#${plateId})`}
      />

      <path
        d="M42.8 25.4c1.1 2 1.7 4.2 1.7 6.6 0 9.6-5.7 15.8-15.4 15.8H19.4L42.8 25.4Z"
        fill={`url(#${plateId})`}
        fillOpacity="0.88"
      />

      <path
        d="M14 48L46.5 15.5"
        stroke={`url(#${seamId})`}
        strokeWidth="5.4"
        strokeLinecap="round"
      />
      <path
        d="M17.5 44.5L43 19"
        stroke="#ffd6c2"
        strokeOpacity="0.85"
        strokeWidth="1.3"
        strokeLinecap="round"
      />

      <path
        d="M22.5 23h7.2"
        stroke="#161820"
        strokeWidth="2.4"
        strokeLinecap="round"
      />
      <path
        d="M22.5 28h3.4"
        stroke="#e04428"
        strokeWidth="2.4"
        strokeLinecap="round"
      />
    </svg>
  )
}
