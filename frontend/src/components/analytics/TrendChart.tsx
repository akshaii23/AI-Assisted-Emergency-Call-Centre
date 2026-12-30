import { Line } from 'react-chartjs-2'
import {
  Chart as ChartJS, CategoryScale, LinearScale, PointElement,
  LineElement, Tooltip, Legend, Filler,
} from 'chart.js'
import type { TrendPoint } from '../../types/index'
import { EmptyState } from '../common/EmptyState'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend, Filler)

interface TrendChartProps {
  data: TrendPoint[]
  period: 'day' | 'week' | 'month'
  onPeriodChange: (p: 'day' | 'week' | 'month') => void
}

export function TrendChart({ data, period, onPeriodChange }: TrendChartProps) {
  const btnCls = (p: string) =>
    `px-3 py-1 text-xs rounded-lg font-medium transition-colors ${
      period === p ? 'bg-navy text-white' : 'border border-[var(--line)] text-[var(--mute)] hover:bg-[var(--bg)]'
    }`

  return (
    <div className="space-y-3">
      <div className="flex gap-2">
        <button className={btnCls('day')}   onClick={() => onPeriodChange('day')}>Daily</button>
        <button className={btnCls('week')}  onClick={() => onPeriodChange('week')}>Weekly</button>
        <button className={btnCls('month')} onClick={() => onPeriodChange('month')}>Monthly</button>
      </div>
      {!data || data.length === 0 ? (
        <EmptyState icon="📈" title="No trend data" message="Incidents will appear here over time." />
      ) : (
        <Line
          data={{
            labels: data.map(d => d.period),
            datasets: [{
              label: 'Incidents',
              data: data.map(d => d.count),
              borderColor: '#0f8b8d',
              backgroundColor: 'rgba(15,139,141,0.1)',
              fill: true,
              tension: 0.3,
              pointRadius: 3,
            }],
          }}
          options={{
            responsive: true,
            plugins: { legend: { display: false } },
            scales: {
              y: { beginAtZero: true, ticks: { stepSize: 1 } },
            },
          }}
        />
      )}
    </div>
  )
}
