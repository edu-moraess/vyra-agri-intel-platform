import type { PredictionList, ValidationImageList } from '../contracts/api'
import { requestJson } from './client'

export function listValidationImages(signal?: AbortSignal): Promise<ValidationImageList> {
  return requestJson<ValidationImageList>('/api/images', signal)
}

export function listPredictions(
  limit = 500,
  signal?: AbortSignal,
): Promise<PredictionList> {
  const safeLimit = Math.min(500, Math.max(1, Math.trunc(limit)))
  return requestJson<PredictionList>(`/api/predictions?limit=${safeLimit}`, signal)
}

export function validationImageUrl(imageId: string): string {
  return `/api/images/${encodeURIComponent(imageId)}`
}
