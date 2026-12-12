import { cn } from '@/lib/utils'

export function ResearchMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 40 40" aria-hidden="true" className={cn('size-9 shrink-0', className)}>
      <rect width="40" height="40" rx="11" fill="var(--primary)" />
      <path d="M8 10l12 4 12-4v17l-12 4-12-4zM20 14v17" stroke="var(--on-primary)" strokeWidth="2" strokeLinejoin="round" fill="none" />
      <path d="M12 22l5-3 7 4 4-6" stroke="var(--on-primary)" strokeWidth="2" strokeLinecap="round" fill="none" />
      <circle cx="28" cy="17" r="2.5" fill="var(--on-primary)" />
    </svg>
  )
}
