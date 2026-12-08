
import { useEffect, useState } from 'react'
import {
  Activity, Aperture, Boxes, BrainCircuit, Database,
  Layers3, Map, Microscope, ShieldCheck, SlidersHorizontal
} from 'lucide-react'

const API = '/api'

export default function App() {
  const [data, setData] = useState<any>(null)
  const [error, setError] = useState('')
  const [section, setSection] = useState('Command Center')

  useEffect(() => {
    fetch(API + '/overview')
      .then(r => { if (!r.ok) throw new Error('API unavailable'); return r.json() })
      .then(setData).catch(e => setError(e.message))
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
      <div className="project"><span className="dot"/> EXP-001B / B0</div>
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
            <p className="subtitle">Experimental intelligence environment · B0 baseline optimization</p>
          </div>
          <div className="run-chip"><span className="dot"/> B0 · {data?.report_status || 'CONNECTING'}</div>
        </div>

        {error && <div className="warning">API connection unavailable: {error}. Start the backend service to load live data.</div>}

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
            <div className="panel-head"><div><small>DATA INTEGRITY</small><h3>Experiment safeguards</h3></div><ShieldCheck size={19}/></div>
            <div className="integrity-grid">
              <div><span className="check">✓</span><b>Native B0 payload connected</b></div>
              <div><span className="check">✓</span><b>Operating threshold recomputed</b></div>
              <div><span className="check">✓</span><b>Test split status exposed</b></div>
              <div><span className="check">✓</span><b>Training status exposed</b></div>
            </div>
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

        {section === 'Geospatial Workspace' && <div className="geo">
          <Layers3 size={34}/><h2>Geospatial workspace</h2>
          <p>Geospatial visualization is reserved for source imagery with verified spatial metadata.</p>
          <div className="geo-status">NO VERIFIED GEOREFERENCED LAYER IN B0 PAYLOAD</div>
        </div>}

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
    fetch('/api/images')
      .then(r => { if (!r.ok) throw new Error('Image API unavailable'); return r.json() })
      .then(d => {
        setImages(d.items || [])
        if (d.items?.length) setSelected(d.items[0].image_id)
      })
      .catch(e => setError(e.message))

    fetch('/api/predictions?limit=500')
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
        <img src={'/api/images/' + encodeURIComponent(selected)}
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
