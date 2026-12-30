import type { Profile } from '../../context/AuthContext'
import { formatAbsolute } from '../../utils/dateUtils'

interface UserTableProps {
  users: Profile[]
  onEdit: (user: Profile) => void
}

export function UserTable({ users, onEdit }: UserTableProps) {
  return (
    <div className="bg-[var(--panel)] rounded-xl border border-[var(--line)] overflow-hidden">
      <table className="w-full text-sm">
        <thead className="bg-[var(--bg)] border-b border-[var(--line)]">
          <tr>
            <th className="text-left px-4 py-2 text-xs font-semibold text-[var(--mute)] uppercase tracking-wide">Name</th>
            <th className="text-left px-4 py-2 text-xs font-semibold text-[var(--mute)] uppercase tracking-wide">Email</th>
            <th className="text-left px-4 py-2 text-xs font-semibold text-[var(--mute)] uppercase tracking-wide">Role</th>
            <th className="text-left px-4 py-2 text-xs font-semibold text-[var(--mute)] uppercase tracking-wide">Created</th>
            <th className="text-left px-4 py-2" />
          </tr>
        </thead>
        <tbody className="divide-y divide-[var(--line)]">
          {users.map(u => (
            <tr key={u.id} className="hover:bg-[var(--bg)] transition-colors">
              <td className="px-4 py-3 font-medium text-[var(--ink)]">{u.full_name ?? '—'}</td>
              <td className="px-4 py-3 text-[var(--mute)]">{u.email}</td>
              <td className="px-4 py-3">
                <span className={`text-xs px-2 py-0.5 rounded-full font-semibold ${
                  u.role === 'administrator' ? 'bg-navy text-white' : 'bg-blue-100 text-blue-800'
                }`}>
                  {u.role}
                </span>
              </td>
              <td className="px-4 py-3 text-xs text-[var(--mute)]">{formatAbsolute(u.created_at)}</td>
              <td className="px-4 py-3">
                <button
                  onClick={() => onEdit(u)}
                  className="text-xs text-calldesk-blue hover:underline"
                >
                  Edit
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
