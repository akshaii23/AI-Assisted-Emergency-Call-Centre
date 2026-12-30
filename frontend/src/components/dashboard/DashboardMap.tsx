import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet'
import { Link } from 'react-router-dom'
import L from 'leaflet'
import type { Incident } from '../../types/index'
import { getPriorityColour } from '../../utils/priorityUtils'
import 'leaflet/dist/leaflet.css'

// Fix default marker icons for Vite + Leaflet
delete (L.Icon.Default.prototype as unknown as Record<string, unknown>)._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
  iconUrl:       'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
  shadowUrl:     'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
})

function makeIcon(colour: string) {
  return L.divIcon({
    className: '',
    html: `<div style="width:14px;height:14px;border-radius:50%;background:${colour};border:2px solid white;box-shadow:0 1px 4px rgba(0,0,0,.4)"></div>`,
    iconSize: [14, 14],
    iconAnchor: [7, 7],
  })
}

interface DashboardMapProps {
  incidents: Incident[]
  heightPx?: number
}

export function DashboardMap({ incidents, heightPx = 280 }: DashboardMapProps) {
  const verified = incidents.filter(i => i.coordinates_verified && i.latitude != null && i.longitude != null)

  if (verified.length === 0) {
    return (
      <div
        style={{ height: heightPx }}
        className="bg-[var(--bg)] rounded-xl flex items-center justify-center text-xs text-[var(--mute)]"
      >
        No verified locations to display
      </div>
    )
  }

  const center: [number, number] = [verified[0].latitude!, verified[0].longitude!]

  return (
    <div style={{ height: heightPx }} className="rounded-xl overflow-hidden">
      <MapContainer
        center={center}
        zoom={10}
        style={{ height: '100%', width: '100%' }}
        scrollWheelZoom={false}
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
              <div className="text-xs space-y-1">
                <div className="font-semibold">{inc.id.slice(0, 8)}</div>
                <div>{inc.incident_type.replace(/_/g, ' ')}</div>
                <div>{inc.location_text}</div>
                <Link to={`/incidents/${inc.id}`} className="text-calldesk-blue underline block">
                  View incident
                </Link>
              </div>
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  )
}
