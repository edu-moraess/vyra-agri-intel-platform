
import { useEffect, useState } from 'react'
import {
  Activity, Aperture, Boxes, BrainCircuit, Database,
  Layers3, Map, Microscope, ShieldCheck, SlidersHorizontal
} from 'lucide-react'

const API = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')

export default function App() {
  const [data, setData] = useState<any>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [section, setSection] = useState('Command Center')

  useEffect(() => {
    const controller = new AbortController()
    let active = true

    const timeout = window.setTimeout(() => {
      controller.abort()
    }, 15000)

    fetch(API + '/overview', { signal: controller.signal })
      .then(async response => {
        const body = await response.json().catch(() => ({}))

        if (!response.ok) {
          const detail =
            body?.detail?.message ||
            body?.detail ||
            'API unavailable'

          throw new Error(String(detail))
        }

        return body
      })
      .then(result => {
        if (!active) return
        setData(result)
        setError('')
      })
      .catch(error => {
        if (!active) return

        setError(
          error.name === 'AbortError'
            ? 'Tempo limite excedido ao carregar os artefatos.'
            : (error.message || 'Falha ao carregar dados operacionais.')
        )
      })
      .finally(() => {
        window.clearTimeout(timeout)
        if (active) setLoading(false)
      })

    return () => {
      active = false
      window.clearTimeout(timeout)
      controller.abort()
    }
  }, [])

  const metrics = data?.metrics || {}
  const nav = [
    ['Command Center', Activity],
    ['Model Observatory', BrainCircuit],
    ['Inference Explorer', Aperture],
    ['Evaluation Lab', Microscope],
    ['Geospatial Workspace', Map],
    ['Data & Provenance', ShieldCheck],
  ] as const

  const cards = [
    ['Ground truth', metrics.ground_truth],
    ['Predictions @ operating point', data?.filtered_prediction_count],
    ['True positives', metrics.tp],
    ['False positives', metrics.fp],
    ['False negatives', metrics.fn],
  ]

  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="brandmark">V</div>
        <div><b>VYRA</b><small>AGRI-INTEL</small></div>
      </div>
      <div className="workspace-label">RESEARCH ENVIRONMENT</div>
      <div className="project"><span className="dot"/> EXP-001A / B0</div>
      <nav>{nav.map(([name, Icon]) =>
        <button className={section === name ? 'active' : ''}
          onClick={() => setSection(name)} key={name}>
          <Icon size={17}/><span>{name}</span>
        </button>)}</nav>
      <div className="side-bottom">
        <div className="status"><span className="dot"/> LOCAL RESEARCH NODE</div>
        <small>ARQTECH LABS · VYRA ECOSYSTEM</small>
      </div>
    </aside>

    <main className="main">
      <header className="topbar">
        <div className="crumb">VYRA <span>/</span> AGRICULTURAL INTELLIGENCE</div>
        <div className="topright"><span className="live-dot"/> RESEARCH MODE
          <div className="avatar">AI</div></div>
      </header>

      <section className="content">
        <div className="eyebrow">MULTIMODAL INTELLIGENCE PLATFORM / 0.1</div>
        <div className="heading-row">
          <div><h1>{section}</h1>
            <p className="subtitle">Native inference workspace · EXP-001A validation</p>
          </div>
          <div className="run-chip"><span className="dot"/> B0 · {data?.operational_status || (loading ? 'LOADING' : 'UNAVAILABLE')}</div>
        </div>

        {loading && (
          <div className="warning" role="status">
            Loading and validating native B0 artifacts…
          </div>
        )}

        {error && (
          <div className="warning" role="alert">
            Operational data unavailable: {error}
          </div>
        )}

        {section === 'Command Center' && <>
          <div className="section-title"><span>EXPERIMENT TELEMETRY</span><span>LIVE ARTIFACT DATA</span></div>
          <div className="metrics">{cards.map(([label, value]) =>
            <div className="metric" key={String(label)}>
              <small>{label}</small><strong>{value ?? '—'}</strong>
              <div className="metric-line"/>
            </div>)}</div>

          <div className="grid-main">
            <div className="panel">
              <div className="panel-head"><div><small>MODEL PERFORMANCE</small><h3>Evaluation metrics</h3></div><Activity size={18}/></div>
              {[
                ['Precision', metrics.precision],
                ['Recall', metrics.recall],
                ['AP @ 50', metrics.map_50],
                ['mAP @ 50:95', metrics.map_50_95]
              ].map(([k,v]) => <div className="metric-row" key={String(k)}>
                <span>{k}</span><b>{v == null ? '—' : Number(v).toFixed(4)}</b>
                <div className="track"><i style={{width: `${Math.max(0,Math.min(100,Number(v||0)*100))}%`}}/></div>
              </div>)}
            </div>
            <div className="panel">
              <div className="panel-head"><div><small>EXPERIMENT IDENTITY</small><h3>Model & provenance</h3></div><Database size={18}/></div>
              <div className="detail"><span>Run ID</span><b>{data?.run_id || '—'}</b></div>
              <div className="detail"><span>Model</span><b>{data?.manifest?.model_name || '—'}</b></div>
              <div className="detail"><span>Backend</span><b>{data?.manifest?.backend || '—'}</b></div>
              <div className="detail"><span>Operating threshold</span><b>{data?.threshold ?? '—'}</b></div>
              <div className="detail"><span>Test split accessed</span><b>{String(data?.test_split_accessed ?? '—')}</b></div>
            </div>
          </div>

          <div className="panel integrity">
            <div className="panel-head">
              <div>
                <small>DATA INTEGRITY</small>
                <h3>Artifact validation</h3>
              </div>
              <ShieldCheck size={19}/>
            </div>

            {!data?.integrity && (
              <p className="muted">
                Integrity status unavailable. Waiting for backend validation.
              </p>
            )}

            {data?.integrity && <>
              <div className="detail">
                <span>Operational state</span>
                <b>
                  {String(data.integrity.status || 'UNKNOWN').toUpperCase()}
                </b>
              </div>

              <div className="integrity-grid">
                {Object.entries(data.integrity.checks || {}).map(
                  ([id, value]) => {
                    const item: any =
                      value && typeof value === 'object' ? value : {}

                    const passed =
                      typeof value === 'boolean'
                        ? value
                        : Boolean(
                            item.ok ??
                            item.passed ??
                            item.valid ??
                            (
                              ['verified', 'pass', 'passed', 'ok']
                                .includes(
                                  String(item.status || '').toLowerCase()
                                )
                            )
                          )

                    const label =
                      item.label ||
                      item.name ||
                      id

                    return (
                      <div key={id}>
                        <span
                          className="check"
                          style={{
                            color: passed ? '#51c5a0' : '#e0a35a'
                          }}
                        >
                          {passed ? '✓' : '!'}
                        </span>
                        <b>{String(label)}</b>
                      </div>
                    )
                  }
                )}
              </div>

              {data.integrity.detail && (
                <p className="muted">
                  {String(data.integrity.detail)}
                </p>
              )}
            </>}
          </div>
        </>}

        {section === 'Model Observatory' && <div className="panel">
          <div className="panel-head"><div><small>MODEL REGISTRY VIEW</small><h3>Active experimental model</h3></div><BrainCircuit/></div>
          <div className="detail"><span>Name</span><b>{data?.manifest?.model_name || '—'}</b></div>
          <div className="detail"><span>Version</span><b>{data?.manifest?.model_version || '—'}</b></div>
          <div className="detail"><span>Checkpoint SHA-256</span><b>{data?.manifest?.model_sha256 || '—'}</b></div>
          <div className="detail"><span>Source revision</span><b>{data?.manifest?.source_revision || '—'}</b></div>
        </div>}

        {section === 'Evaluation Lab' && <div className="panel">
          <div className="panel-head"><div><small>VALIDATION RESULTS</small><h3>Native B0 evaluation</h3></div><SlidersHorizontal/></div>
          <p className="muted">Metrics below are read from the native artifact payload. The validation set contains two images; results should not be interpreted as generalization evidence.</p>
          {Object.entries(metrics).map(([k,v]) => <div className="detail" key={k}><span>{k}</span><b>{typeof v === 'number' ? v.toFixed(6) : JSON.stringify(v)}</b></div>)}
        </div>}

        {section === 'Inference Explorer' && <InferencePanel/>}

        {section === 'Geospatial Workspace' && <GeospatialPanel/>}

        {section === 'Data & Provenance' && <div className="panel">
          <div className="panel-head"><div><small>TRACEABILITY</small><h3>Run manifest</h3></div><Boxes/></div>
          {Object.entries(data?.manifest || {}).map(([k,v]) =>
            <div className="detail" key={k}><span>{k}</span><b>{String(v)}</b></div>)}
        </div>}

        <footer>VYRA AGRI-INTEL <span>·</span> ARQTECH LABS <span>·</span> EXPERIMENTAL RESEARCH BUILD</footer>
      </section>
    </main>
  </div>
}


function InferencePanel() {
  const [images, setImages] = useState<any[]>([])
  const [selected, setSelected] = useState('')
  const [predictions, setPredictions] = useState<any[]>([])
  const [total, setTotal] = useState(0)
  const [showBoxes, setShowBoxes] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    fetch(API + '/images')
      .then(r => { if (!r.ok) throw new Error('Image API unavailable'); return r.json() })
      .then(d => {
        setImages(d.items || [])
        if (d.items?.length) setSelected(d.items[0].image_id)
      })
      .catch(e => setError(e.message))

    fetch(API + '/predictions?limit=500')
      .then(r => r.json())
      .then(d => {
        setPredictions(d.items || [])
        setTotal(d.total || 0)
      })
      .catch(e => setError(e.message))
  }, [])

  const current = predictions.filter(p => p.image_id === selected)

  return <div className="panel">
    <div className="panel-head">
      <div><small>VISUAL INFERENCE WORKSPACE</small>
        <h3>Image inspection & detections</h3></div>
      <Aperture/>
    </div>

    {error && <div className="warning">{error}</div>}

    <div style={{display:'flex',gap:12,flexWrap:'wrap',alignItems:'center',marginBottom:16}}>
      <select value={selected} onChange={e => setSelected(e.target.value)}
        style={{background:'#142638',color:'#dceaf5',padding:11,border:'1px solid #29485b',borderRadius:5,flex:1,minWidth:180}}>
        {images.map(im => <option key={im.image_id} value={im.image_id}>{im.image_id}</option>)}
      </select>
      <label style={{fontSize:11,color:'#a9bfd0',display:'flex',gap:8,alignItems:'center'}}>
        <input type="checkbox" checked={showBoxes}
          onChange={e => setShowBoxes(e.target.checked)}/>
        Show detections
      </label>
    </div>

    {selected && <div style={{background:'#050b12',border:'1px solid #26394b',borderRadius:7,padding:8}}>
      <div style={{position:'relative',width:'100%',maxWidth:900,margin:'auto'}}>
        <img src={API + '/images/' + encodeURIComponent(selected)}
          alt={'Validation image ' + selected}
          style={{display:'block',width:'100%',height:'auto'}}
          onError={() => setError('Could not load the source image.')}/>
        {showBoxes && <svg viewBox="0 0 1024 1024"
          preserveAspectRatio="none"
          style={{position:'absolute',inset:0,width:'100%',height:'100%',pointerEvents:'none'}}>
          {current.map((p,i) => {
            const b = p.bbox_xyxy || []
            if (b.length !== 4) return null
            const [x1,y1,x2,y2] = b.map(Number)
            if (![x1,y1,x2,y2].every(Number.isFinite)) return null
            return <g key={p.prediction_id || i}>
              <rect x={x1} y={y1} width={Math.max(0,x2-x1)}
                height={Math.max(0,y2-y1)} fill="none"
                stroke="#54d6ff" strokeWidth="2"/>
            </g>
          })}
        </svg>}
      </div>
    </div>}

    <div className="integrity-grid" style={{marginTop:16}}>
      <div><span className="check">●</span><b>{current.length} detections on selected image</b></div>
      <div><span className="check">●</span><b>{total} detections across validation images</b></div>
    </div>
    <p className="muted">
      Cyan boxes represent B0 predictions at confidence ≥ operating threshold.
      This viewer displays predictions, not ground-truth annotations.
    </p>
  </div>
}


function GeospatialPanel() {
  const [spatial, setSpatial] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [selectedTile, setSelectedTile] = useState('ALL')
  const [minScore, setMinScore] = useState(0.25)

  useEffect(() => {
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 15000)
    fetch(API + '/geospatial', { signal: controller.signal })
      .then(async response => {
        const body = await response.json().catch(() => ({}))
        if (!response.ok) {
          throw new Error(body?.detail?.message || body?.detail || 'Geospatial API unavailable')
        }
        return body
      })
      .then(body => {
        setSpatial(body)
        const threshold = Number(body.threshold)
        if (Number.isFinite(threshold)) setMinScore(threshold)
      })
      .catch(e => setError(e.name === 'AbortError'
        ? 'Tempo limite excedido ao carregar dados geoespaciais.'
        : e.message))
      .finally(() => {
        window.clearTimeout(timeout)
        setLoading(false)
      })
    return () => {
      window.clearTimeout(timeout)
      controller.abort()
    }
  }, [])

  const tiles = spatial?.tiles || []
  const selected = tiles.find((tile: any) => tile.tile_id === selectedTile)
  const visibleTiles = selectedTile === 'ALL' ? tiles : tiles.filter((tile: any) => tile.tile_id === selectedTile)
  const visibleDetections = visibleTiles.flatMap((tile: any) =>
    (tile.detections || [])
      .filter((d: any) => Number(d.score) >= minScore)
      .map((d: any) => ({ ...d, tile_id: tile.tile_id, source_id: tile.source_id, split: tile.split }))
  )
  const sourceGroups = visibleTiles.reduce((acc: any, tile: any) => {
    const key = tile.source_id || 'UNKNOWN_SOURCE'
    ;(acc[key] ||= []).push(tile)
    return acc
  }, {})
  const scoreLabel = (value: number) => (value * 100).toFixed(0) + '%'

  return <div className="panel">
    <div className="panel-head">
      <div><small>EXP-001A · SPATIAL SIDECAR</small>
        <h3>Geospatial workspace</h3></div>
      <Layers3/>
    </div>
    {loading && <div className="warning" role="status">Loading spatial manifest and B0 detections…</div>}
    {error && <div className="warning" role="alert">Geospatial data unavailable: {error}</div>}
    {spatial && <>
      <div className="integrity-grid">
        <div><span className="check">●</span><b>{spatial.crs?.properties?.name || 'CRS unavailable'}</b></div>
        <div><span className="check">●</span><b>{tiles.length} spatial tiles</b></div>
        <div><span className="check">●</span><b>{visibleDetections.length} visible detections</b></div>
      </div>
      <p className="muted">
        Coordinates are in UTM metres. Detection centres are transformed from
        pixel coordinates using the tile affine transform. This is a derived
        sidecar, not embedded JPEG georeferencing.
      </p>

      <div style={{display:'flex',gap:12,flexWrap:'wrap',alignItems:'end',marginTop:18,marginBottom:12}}>
        <label style={{display:'grid',gap:6,color:'#a9bfd0',fontSize:11,flex:'1 1 220px'}}>
          TILE / IMAGE
          <select value={selectedTile} onChange={e => setSelectedTile(e.target.value)}
            style={{background:'#142638',color:'#dceaf5',padding:11,border:'1px solid #29485b',borderRadius:5}}>
            <option value="ALL">All validation tiles</option>
            {tiles.map((tile: any) => <option key={tile.tile_id} value={tile.tile_id}>{tile.tile_id} · {tile.split}</option>)}
          </select>
        </label>
        <label style={{display:'grid',gap:6,color:'#a9bfd0',fontSize:11,flex:'1 1 220px'}}>
          MINIMUM CONFIDENCE: {scoreLabel(minScore)}
          <input type="range" min={Number(spatial.threshold || 0)} max="1" step="0.01"
            value={minScore} onChange={e => setMinScore(Number(e.target.value))}/>
        </label>
      </div>

      {Object.entries(sourceGroups).map(([source, sourceTiles]: [string, any]) => {
        const all = sourceTiles.flatMap((t: any) => t.footprint || [])
        if (!all.length) return null
        const xs = all.map((p: number[]) => Number(p[0]))
        const ys = all.map((p: number[]) => Number(p[1]))
        const minX = Math.min(...xs), maxX = Math.max(...xs)
        const minY = Math.min(...ys), maxY = Math.max(...ys)
        const padX = Math.max((maxX-minX)*0.08, 0.5)
        const padY = Math.max((maxY-minY)*0.08, 0.5)
        const x0=minX-padX, x1=maxX+padX, y0=minY-padY, y1=maxY+padY
        const sx=(x: number) => 30 + (x-x0)/(x1-x0)*840
        const sy=(y: number) => 170 - (y-y0)/(y1-y0)*140
        return <div key={source} style={{marginTop:20}}>
          <div className="panel-head">
            <div><small>SOURCE ORTHOMOSAIC</small><h3>{source}</h3></div>
            <span className="muted">{sourceTiles.length} tiles</span>
          </div>
          <svg viewBox="0 0 900 210" role="img"
            aria-label={'Spatial tile footprints for ' + source}
            style={{width:'100%',background:'#07121d',border:'1px solid #26394b',borderRadius:7}}>
            {sourceTiles.map((tile: any) => {
              const pts=(tile.footprint || []).map((p: number[])=>`${sx(p[0])},${sy(p[1])}`).join(' ')
              if (!pts) return null
              const active = selectedTile === 'ALL' || selectedTile === tile.tile_id
              return <g key={tile.tile_id} opacity={active ? 1 : 0.35}>
                <polygon points={pts} fill={selectedTile === tile.tile_id ? '#3d9bdb' : '#3d9bdb'}
                  fillOpacity={selectedTile === tile.tile_id ? '.34' : '.16'}
                  stroke={selectedTile === tile.tile_id ? '#e0a35a' : '#3d9bdb'} strokeWidth={selectedTile === tile.tile_id ? '2.5' : '1.5'}/>
                <text x={sx(tile.footprint[0][0])+4} y={sy(tile.footprint[0][1])+12}
                  fill="#dceaf5" fontSize="9">{tile.tile_id}</text>
                {(tile.detections || []).filter((d: any) => Number(d.score) >= minScore).map((d: any, i: number) =>
                  <circle key={d.prediction_id || i}
                    cx={sx(d.coordinates[0])} cy={sy(d.coordinates[1])}
                    r={selectedTile === tile.tile_id ? "3" : "2.2"} fill="#e0a35a" opacity=".9"/>
                )}
              </g>
            })}
          </svg>
          <div className="detail"><span>UTM extent X</span><b>{minX.toFixed(2)} – {maxX.toFixed(2)} m</b></div>
          <div className="detail"><span>UTM extent Y</span><b>{minY.toFixed(2)} – {maxY.toFixed(2)} m</b></div>
        </div>
      })}

      <div className="panel" style={{marginTop:18}}>
        <div className="panel-head"><div><small>SPATIAL DETECTION INDEX</small><h3>Mapped detections</h3></div></div>
        {visibleDetections.length === 0 && <p className="muted">No detections match the current tile and confidence filters.</p>}
        {visibleDetections.slice(0, 30).map((d: any, i: number) =>
          <div className="detail" key={d.prediction_id || i}>
            <span>{d.tile_id} · {d.prediction_id || 'prediction'}</span>
            <b>{scoreLabel(Number(d.score))} · E {Number(d.coordinates[0]).toFixed(2)} / N {Number(d.coordinates[1]).toFixed(2)} m</b>
          </div>
        )}
        {visibleDetections.length > 30 && <p className="muted">Showing 30 of {visibleDetections.length} detections. The map includes all filtered points.</p>}
      </div>

      <div className="warning" style={{marginTop:16}}>
        Provenance: {spatial.provenance_status}. Validate against original source
        rasters and confirm image orientation/resampling before production use.
      </div>
      <p className="muted">Operating confidence threshold: {spatial.threshold}. The slider applies an additional client-side filter; it cannot reveal predictions below the API operating threshold.</p>
    </>}
  </div>
}
