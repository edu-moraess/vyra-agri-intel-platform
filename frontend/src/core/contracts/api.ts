export interface IntegrityCheck {
  id: string
  label: string
  ok: boolean
  count?: number
}

export interface IntegrityState {
  status: string
  checks: IntegrityCheck[]
  detail: string | null
}

export interface OverviewMetrics {
  ground_truth?: number
  tp?: number
  fp?: number
  fn?: number
  precision?: number
  recall?: number
  map_50?: number
  map_50_95?: number
  [key: string]: number | string | null | undefined
}

export interface OverviewPayload {
  run_id?: string
  metrics: OverviewMetrics
  threshold: number
  prediction_candidates: number
  filtered_prediction_count: number
  per_image_recomputed?: Record<string, number>
  report_status?: string
  test_split_accessed?: boolean
  training_executed?: boolean
  manifest: Record<string, unknown>
  operational_status: string
  integrity: IntegrityState
}

export interface ValidationImage {
  image_id: string
  filename: string
}

export interface ValidationImageList {
  items: ValidationImage[]
  total: number
}

export interface Prediction {
  prediction_id?: string
  image_id: string
  score: number
  bbox_xyxy?: number[]
  [key: string]: unknown
}

export interface PredictionList {
  total: number
  items: Prediction[]
  threshold: number
}

export interface SpatialDetection {
  prediction_id?: string
  score: number
  bbox_xyxy_px: number[]
  pixel_center: number[]
  coordinates: number[]
}

export interface SpatialTile {
  tile_id: string
  split?: string
  source_id?: string
  image_path?: string
  crs: string
  width_px: number
  height_px: number
  bounds_xy?: number[]
  transform_status?: string
  detection_count: number
  detections: SpatialDetection[]
  footprint: number[][]
}

export interface GeospatialWorkspace {
  type: 'FeatureCollection'
  crs: { type: string; properties: { name: string } }
  schema: string
  experiment?: string
  dataset_version?: string
  source_manifest_sha256?: string
  coordinate_units?: string
  pixel_size_nominal_m?: number
  provenance_status: string
  threshold: number
  tiles: SpatialTile[]
  features: Array<Record<string, unknown>>
  feature_count: number
  limitations: string[]
}
