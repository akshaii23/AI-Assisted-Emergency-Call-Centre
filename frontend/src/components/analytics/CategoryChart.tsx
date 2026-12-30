import { Doughnut } from 'react-chartjs-2'
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from 'chart.js'
import type { CategoryCount } from '../../types/index'
import { EmptyState } from '../common/EmptyState'

ChartJS.register(ArcElement, Tooltip, Legend)

const COLOURS = ['#d62839', '#e8920c', '#0f8b8d', '#2f5bd8', '#14213d', '#6c757d']

function typeLabel(t: string) {
  return t.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
}

export function CategoryChart({ data }: { data: CategoryCount[] }) {
  if (!data || data.length === 0) {
    return <EmptyState icon="📊" title="No data" message="No incidents to chart." />
  }

  const chartData = {
    labels: data.map(d => typeLabel(d.incident_type)),
    datasets: [{
      data: data.map(d => d.count),
      backgroundColor: COLOURS,
      borderWidth: 2,
      borderColor: '#fff',
    }],
  }

  return (
    <Doughnut
      data={chartData}
      options={{
        responsive: true,
        plugins: {
          legend: { position: 'right', labels: { font: { size: 11 } } },
        },
      }}
    />
  )
}
