import { Bar } from 'react-chartjs-2'
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Tooltip, Legend } from 'chart.js'
import type { PriorityCount } from '../../types/index'
import { getPriorityColour, getPriorityLabel } from '../../utils/priorityUtils'
import { EmptyState } from '../common/EmptyState'

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend)

export function PriorityChart({ data }: { data: PriorityCount[] }) {
  if (!data || data.length === 0) {
    return <EmptyState icon="📊" title="No data" message="No incidents to chart." />
  }

  const chartData = {
    labels: data.map(d => getPriorityLabel(d.priority_suggestion)),
    datasets: [{
      label: 'Incidents',
      data: data.map(d => d.count),
      backgroundColor: data.map(d => getPriorityColour(d.priority_suggestion)),
    }],
  }

  return (
    <Bar
      data={chartData}
      options={{
        indexAxis: 'y' as const,
        responsive: true,
        plugins: { legend: { display: false } },
      }}
    />
  )
}
