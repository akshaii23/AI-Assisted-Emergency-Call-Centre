import type { ReactNode } from 'react'

export function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen bg-[var(--bg)] flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="flex items-center gap-3 mb-8 justify-center">
          <div className="w-10 h-10 rounded-xl bg-calldesk-red flex items-center justify-center">
            <span className="text-white font-heading font-bold text-xl">+</span>
          </div>
          <div>
            <div className="font-heading font-bold text-navy text-lg">CallDesk AI</div>
            <div className="text-sm text-gray-500">Emergency call centre</div>
          </div>
        </div>
        {children}
      </div>
    </div>
  )
}
