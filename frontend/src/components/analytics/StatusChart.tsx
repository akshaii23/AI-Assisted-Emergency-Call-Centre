import { Bar } from 'react-chartjs-2'
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Tooltip, Legend } from 'chart.js'
import type { StatusCount } from '../../types/index'
import { EmptyState } from '../common/EmptyState'

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend)

const STATUS_COLOURS: Record<string, string> = {
  new:       '#2f5bd8',
  reviewing: '#e8920c',
  verified:  '#0f8b8d',
  resolved:  '#22c55e',
  closed:    '#6c757d',
}

function labelOf(s: string) {
  return s.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
}

export function StatusChart({ data }: { data: StatusCount[] }) {
  if (!data || data.length === 0) {
    return <EmptyState icon="📊" title="No data" message="No incidents to chart." />
  }

  const chartData = {
    labels: data.map(d => labelOf(d.status)),
    datasets: [{
      label: 'Incidents',
      data: data.map(d => d.count),
      backgroundColor: data.map(d => STATUS_COLOURS[d.status] ?? '#6c757d'),
    }],
  }

  return (
    <Bar
      data={chartData}
      options={{
        responsive: true,
        plugins: { legend: { display: false } },
      }}
    />
  )
}
