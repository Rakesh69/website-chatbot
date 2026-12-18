import Link from "next/link";

export function Mark({ size = 32 }: { size?: number }) {
  return (
    <span className="brand-mark" style={{ width: size, height: size }} aria-hidden="true">
      <svg viewBox="0 0 24 24" width={size * 0.55} height={size * 0.55} fill="none">
        <path
          d="M6 16.5V8.2A2.2 2.2 0 0 1 8.2 6h7.6A2.2 2.2 0 0 1 18 8.2v5.1A2.2 2.2 0 0 1 15.8 15.5H10l-4 2.4v-1.4Z"
          stroke="white"
          strokeWidth="1.7"
          strokeLinejoin="round"
        />
      </svg>
    </span>
  );
}

export function Brand({ href = "/" }: { href?: string }) {
  return (
    <Link href={href} className="brand">
      <Mark />
      <span className="brand-name">Website Chatbot</span>
    </Link>
  );
}
