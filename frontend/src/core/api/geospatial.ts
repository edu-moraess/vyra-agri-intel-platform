import type { GeospatialWorkspace } from '../contracts/api'
import { requestJson } from './client'

export function getGeospatialWorkspace(
  signal?: AbortSignal,
): Promise<GeospatialWorkspace> {
  return requestJson<GeospatialWorkspace>('/api/geospatial', signal)
}
