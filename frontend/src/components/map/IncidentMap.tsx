import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet'
import { Link } from 'react-router-dom'
import L from 'leaflet'
import type { Incident } from '../../types/index'
import { getPriorityColour } from '../../utils/priorityUtils'
import 'leaflet/dist/leaflet.css'

delete (L.Icon.Default.prototype as unknown as Record<string, unknown>)._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
  iconUrl:       'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
  shadowUrl:     'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
})

function makeIcon(colour: string) {
  return L.divIcon({
    className: '',
    html: `<div style="width:16px;height:16px;border-radius:50%;background:${colour};border:2.5px solid white;box-shadow:0 2px 6px rgba(0,0,0,.35)"></div>`,
    iconSize: [16, 16],
    iconAnchor: [8, 8],
  })
}

interface IncidentMapProps {
  incidents: Incident[]
}

export function IncidentMap({ incidents }: IncidentMapProps) {
  const verified = incidents.filter(i => i.coordinates_verified && i.latitude != null && i.longitude != null)
  const center: [number, number] = verified.length > 0
    ? [verified[0].latitude!, verified[0].longitude!]
    : [51.505, -0.09]

  return (
    <MapContainer
      center={center}
      zoom={verified.length > 0 ? 10 : 3}
      style={{ height: '100%', width: '100%' }}
      scrollWheelZoom
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {verified.map(inc => (
        <Marker
          key={inc.id}
          position={[inc.latitude!, inc.longitude!]}
          icon={makeIcon(getPriorityColour(inc.priority_suggestion))}
        >
          <Popup>
            <div className="text-xs space-y-1 min-w-32">
              <div className="font-semibold text-sm">{inc.id.slice(0, 8)}</div>
              <div>{inc.incident_type.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())}</div>
              <div className="text-gray-500">{inc.location_text}</div>
              <Link to={`/incidents/${inc.id}`} className="text-blue-600 underline block font-medium">
                View incident →
              </Link>
            </div>
          </Popup>
        </Marker>
      ))}
    </MapContainer>
  )
}
