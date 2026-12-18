import type { OverviewPayload } from '../contracts/api'
import { requestJson } from './client'

export function getOverview(signal?: AbortSignal): Promise<OverviewPayload> {
  return requestJson<OverviewPayload>('/api/overview', signal)
}
