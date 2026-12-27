
import { useEffect, useState } from 'react'

import {
  demoData,
  localBenchmarkReport,
  deviceCatalog,
  pqcAlgorithms,
  integrationEvidence,
  messageIdPreview
} from './data'

import {
  API_SECTIONS,
  endpoints,
  fetchSection,
  formatTimestamp,
  latestFirst,
  exportCsv
} from './api'

import evaluation from './evaluation.json'
import envelope from './envelope_results.json'
import './App.css'

const navigation = [
  ['overview', 'Overview', 'grid'],
  ['devices', 'IoT Devices', 'cpu'],
  ['telemetry', 'Live Telemetry', 'activity'],
  ['security', 'Security Center', 'shield'],
  ['intelligence', 'AI Intelligence', 'brain'],
  ['quantum', 'Quantum Lab', 'atom'],
  ['integration', 'Integration', 'network']
]

const iconPaths = {
  grid: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  cpu: 'M6 6h12v12H6z M9 9h6v6H9z M9 2v4 M15 2v4 M9 18v4 M15 18v4 M2 9h4 M2 15h4 M18 9h4 M18 15h4',
  activity: 'M2 12h5l3-8 4 16 3-8h5',
  shield: 'M12 2l9 4v6c0 5-5 9-9 10-4-1-9-5-9-10V6z M8 12l3 3 5-6',
  brain: 'M12 4v16 M12 6C5 0 2 9 6 12c-5 4 1 12 6 7 M12 6c7-6 10 3 6 6 5 4-1 12-6 7',
  atom: 'M12 12h.01 M12 2c8 0 8 20 0 20S4 2 12 2 M3 7c4-7 21 3 18 10S-1 14 3 7 M3 17c-4-7 14-17 18-10S7 24 3 17',
  network: 'M9 2h6v6H9z M2 16h6v6H2z M16 16h6v6h-6z M12 8v4 M5 16v-4h14v4',
  refresh: 'M20 7a9 9 0 1 0 1 9 M20 2v5h-5',
  download: 'M12 3v12 M7 10l5 5 5-5 M4 17v4h16v-4',
  menu: 'M3 6h18 M3 12h18 M3 18h18',
  clock: 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20 M12 6v6l4 2',
  alert: 'M12 3L2 21h20z M12 9v5 M12 17h.01',
  lock: 'M5 10h14v12H5z M8 10V6a4 4 0 0 1 8 0v4',
  search: 'M10 3a7 7 0 1 0 0 14 7 7 0 0 0 0-14 M15 15l6 6',
  chevron: 'M9 5l7 7-7 7',
  check: 'M4 12l5 5L20 6'
}

function Icon({ name, size = 20 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.65"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={iconPaths[name] || iconPaths.grid} />
    </svg>
  )
}

function Badge({ children }) {
  const value = String(children ?? 'Unknown')
  const lower = value.toLowerCase()

  const kind = [
    'online', 'normal', 'resolved',
    'pass', 'reported pass', 'passed'
  ].includes(lower)
    ? 'success'
    : [
      'high', 'attack', 'suspicious',
      'offline', 'failed'
    ].includes(lower)
      ? 'danger'
      : [
        'unknown', 'pending', 'medium',
        'new', 'not connected', 'demo'
      ].includes(lower)
        ? 'warning'
        : 'info'

  return <span className={`badge ${kind}`}>{value}</span>
}

function Panel({ title, subtitle, action, children }) {
  return (
    <section className="panel">
      <div className="panel-header">
        <div>
          <h2>{title}</h2>
          {subtitle && <p>{subtitle}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  )
}

function Metric({ label, value, detail, icon, color }) {
  return (
    <div className="metric-card" style={{ '--accent': color }}>
      <div className="metric-top">
        <span>{label}</span>
        <div className="metric-icon">
          <Icon name={icon} />
        </div>
      </div>
      <strong>{value}</strong>
      <small>{detail}</small>
    </div>
  )
}

function Empty({ title = 'No records', children }) {
  return (
    <div className="empty-state">
      <div className="empty-icon">
        <Icon name="activity" size={26} />
      </div>
      <h3>{title}</h3>
      <p>{children}</p>
    </div>
  )
}

function Filter({ label, value, options, onChange }) {
  return (
    <label className="filter">
      <span>{label}</span>
      <select
        value={value}
        onChange={event => onChange(event.target.value)}
      >
        {options.map(option => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    </label>
  )
}

function Table({ columns, rows }) {
  if (!rows.length) {
    return (
      <Empty title="No matching records">
        Try changing or resetting the filters.
      </Empty>
    )
  }

  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            {columns.map(column => (
              <th key={column.key}>{column.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((record, index) => (
            <tr key={
              `${record.alert_id ??
                record.event_id ??
                record.prediction_id ??
                record.message_id ??
                record.device_id ??
                record.id ??
                'record'}-${index}`
            }>
              {columns.map(column => (
                <td key={column.key}>
                  {column.render
                    ? column.render(record)
                    : String(record[column.key] ?? '—')}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

const timestampColumn = {
  key: 'timestamp',
  label: 'Timestamp (UTC)',
  render: row => formatTimestamp(row.timestamp)
}

const badgeColumn = (key, label) => ({
  key,
  label,
  render: row => <Badge>{row[key]}</Badge>
})

const deviceColumns = [
  { key: 'device_id', label: 'Device ID' },
  { key: 'sensor_id', label: 'Sensor ID' },
  { key: 'sensor_type', label: 'Sensor Type' },
  { key: 'unit', label: 'Unit' },
  badgeColumn('status', 'Status')
]

const telemetryColumns = [
  { key: 'id', label: 'Reading ID' },
  { key: 'device_id', label: 'Device' },
  { key: 'sensor_id', label: 'Sensor' },
  { key: 'sensor_type', label: 'Type' },
  { key: 'value', label: 'Value' },
  { key: 'unit', label: 'Unit' },
  timestampColumn,
  { key: 'message_id', label: 'Message ID' }
]

const eventColumns = [
  { key: 'event_id', label: 'Event ID' },
  { key: 'device_id', label: 'Device' },
  badgeColumn('event_type', 'Event Type'),
  { key: 'attack_type', label: 'Attack Type' },
  badgeColumn('ground_truth_label', 'Ground Truth'),
  timestampColumn,
  { key: 'source', label: 'Source' }
]

const alertColumns = [
  { key: 'alert_id', label: 'Alert ID' },
  { key: 'device_id', label: 'Device' },
  { key: 'alert_type', label: 'Alert Type' },
  badgeColumn('severity', 'Severity'),
  badgeColumn('status', 'Status'),
  timestampColumn,
  { key: 'source', label: 'Source' }
]

const predictionColumns = [
  badgeColumn('prediction', 'Prediction'),
  { key: 'source', label: 'Source' },
  { key: 'telemetry_id', label: 'Reading ID' },
  { key: 'device_id', label: 'Device' },
  { key: 'input_event_id', label: 'Input Event' },
  { key: 'model_type', label: 'Model' },
  { key: 'model_version', label: 'Version' },
  { key: 'prediction_id', label: 'Prediction ID' },
  { key: 'score', label: 'Score' },
  { key: 'score_type', label: 'Score Type' },
  timestampColumn
]

const metricColumns = [
  { key: 'model_type', label: 'Model Type',
    render: row => row.model_type ?? row.model ?? '—' },
  { key: 'model_version', label: 'Experiment' },
  { key: 'accuracy', label: 'Accuracy' },
  { key: 'precision', label: 'Precision' },
  { key: 'recall', label: 'Recall' },
  { key: 'f1', label: 'F1-score' },
  { key: 'latency_ms', label: 'Batch (ms)', render: row => row.latency_ms?.toFixed(3) ?? '—' }
]

const benchmarkColumns = [
  { key: 'algorithm', label: 'Algorithm' },
  { key: 'operation', label: 'Operation' },
  { key: 'latency_ms', label: 'Average (ms)' },
  { key: 'median_ms', label: 'Median (ms)' },
  { key: 'p95_ms', label: 'P95 (ms)' },
  { key: 'input_bytes', label: 'Input (B)' },
  { key: 'output_bytes', label: 'Output (B)' },
  { key: 'overhead_bytes', label: 'Overhead (B)' },
  { key: 'iterations', label: 'Iterations' },
  { key: 'status', label: 'Result', render: row => row.status ? <Badge>{row.status}</Badge> : '—' }
]

function SensorCard({ device, records }) {
  const history = records
    .filter(row =>
      row.device_id === device.device_id &&
      row.sensor_id === device.sensor_id &&
      typeof row.value === 'number' &&
      Number.isFinite(row.value)
    )
    .sort(latestFirst)
    .slice(0, 20)
    .reverse()

  const latest = history.at(-1)

  const values = history.map(row => row.value)

  const min = Math.min(device.min, ...values)
  const max = Math.max(device.max, ...values)

  const points = values.map((value, i) => [
    values.length === 1 ? 150 : i / (values.length - 1) * 300,
    100 - ((value - min) / (max - min || 1)) * 85
  ])

  const line = points
    .map(point => point.join(','))
    .join(' ')

  const gradientId = `gradient-${device.device_id}`

  return (
    <article
      className="sensor-card"
      style={{ '--accent': device.color }}
    >
      <div className="sensor-header">
        <div>
          <span className="eyebrow">{device.device_id}</span>
          <h3>{device.name}</h3>
        </div>
        <div className="metric-icon">
          <Icon name="activity" />
        </div>
      </div>

      <div className="sensor-value">
        {latest ? latest.value.toFixed(2) : '—'}
        <span>{device.unit === 'C' ? '°C' : device.unit}</span>
      </div>

      {points.length > 1 ? (
        <svg
          className="sparkline"
          viewBox="0 0 300 110"
          role="img"
          aria-label={`${device.name} reading trend`}
        >
          <defs>
            <linearGradient
              id={gradientId}
              x1="0" y1="0" x2="0" y2="1"
            >
              <stop
                offset="0%"
                stopColor={device.color}
                stopOpacity=".32"
              />
              <stop
                offset="100%"
                stopColor={device.color}
                stopOpacity="0"
              />
            </linearGradient>
          </defs>

          {[25, 50, 75, 100].map(y => (
            <line
              key={y}
              x1="0" y1={y}
              x2="300" y2={y}
              stroke="currentColor"
              opacity=".08"
            />
          ))}

          <polygon
            points={`0,110 ${line} 300,110`}
            fill={`url(#${gradientId})`}
          />

          <polyline
            points={line}
            stroke={device.color}
            strokeWidth="2.5"
            fill="none"
            strokeLinejoin="round"
            strokeLinecap="round"
          />
        </svg>
      ) : (
        <div className="chart-placeholder">
          Insufficient history
        </div>
      )}

      <div className="sensor-footer">
        <span>Simulated range</span>
        <strong>
          {device.min} – {device.max} {device.unit}
        </strong>
      </div>

      <small className="muted">
        {latest
          ? formatTimestamp(latest.timestamp)
          : 'No readings available'}
      </small>
    </article>
  )
}

const experiments = [
  ['ML vs QML', 'Five paired runs on Edge-IIoTset · 200 training and 100 test samples per run · four features',
    'Four simulated qubits. The subsets may overlap. These results do not establish a general quantum advantage.'],
  ['Sensors', 'Synthetic dataset V2 · 5,943 test windows · 22 features',
    'One simulation run was held out. Performance on factory equipment is unknown.'],
  ['Network', 'Edge-IIoTset · 31,560 test samples · 42 features',
    'Network classification uses a separate input format from the sensor model.']
]

const measures = [
  ['accuracy', 'Accuracy'], ['balanced_accuracy', 'Balanced accuracy'],
  ['precision', 'Precision'], ['recall', 'Recall'], ['f1_score', 'F1-score'],
  ['false_positive_rate', 'False positive rate'], ['batch_ms', 'Batch inference']
]

function ResearchResults() {
  const [index, setIndex] = useState(0)
  const [name, description, note] = experiments[index]
  const { rows, file } = evaluation.groups[index]
  const sourceUrl = 'https://github.com/Q-iot-project/Q-IoT-Sentinel/blob/' +
    evaluation.commit + '/' + file

  return (
    <Panel title="Recorded experiments" subtitle={description}
      action={<button className="button subtle" onClick={() =>
        exportCsv('research-' + file.split('/').pop().replace('.json', '.csv'),
          rows, Object.keys(rows[0]))}>Export CSV</button>}>
      <div className="segmented research-switch">
        {experiments.map(([label], i) => (
          <button key={label} aria-pressed={name === label}
            className={i === index ? 'selected' : ''} onClick={() => setIndex(i)}>
            {label}
          </button>
        ))}
      </div>
      <div className="research-grid">
        <div className="research-key">Metric</div>
        {rows.map(row => <strong key={row.model}>{row.model}</strong>)}
        {measures.map(([key, label]) => (
          <div key={key} className="research-row">
            <span>{label}</span>
            {rows.map(row => {
              const value = row[key]
              const time = key === 'batch_ms'
              return <div key={row.model}>
                {value == null ? '—' : time
                  ? value.toFixed(2) + ' ms' : (value * 100).toFixed(2) + '%'}
                {!time && value != null &&
                  <div className="research-track"><div style={{ width: value * 100 + '%' }} /></div>}
              </div>
            })}
          </div>
        ))}
      </div>
      <p className="muted">{note} Lower false positive rates and shorter times are preferable.
        {' '}<a className="research-link" href={sourceUrl} target="_blank" rel="noreferrer">View source data</a>
      </p>
    </Panel>
  )
}

function App() {
  const [page, setPage] = useState('overview')
  const [source, setSource] = useState(import.meta.env.VITE_LAB === '1' ? 'api' : 'demo')
  const [mobileMenu, setMobileMenu] = useState(false)

  const [refresh, setRefresh] = useState(0)
  const [apiData, setApiData] = useState({})
  const [statuses, setStatuses] = useState({})
  const [errors, setErrors] = useState({})
  const [lastRefresh, setLastRefresh] = useState(null)
  const [autoRefresh, setAutoRefresh] = useState(import.meta.env.VITE_LAB === '1')

  const [deviceStatus, setDeviceStatus] = useState('All')
  const [telemetryDevice, setTelemetryDevice] = useState('All')
  const [eventType, setEventType] = useState('All')
  const [severity, setSeverity] = useState('All')
  const [alertStatus, setAlertStatus] = useState('All')
  const [model, setModel] = useState('All')
  const [stream, setStream] = useState('All')
  const [prediction, setPrediction] = useState('All')
  const [search, setSearch] = useState('')
  const [previewV03, setPreviewV03] = useState(false)

  const configuredCount = API_SECTIONS.filter(
    key => endpoints[key]
  ).length

  useEffect(() => {
    if (source !== 'api') return

    const controller = new AbortController()

    async function load() {
      setStatuses(Object.fromEntries(
        API_SECTIONS.map(key => [
          key,
          endpoints[key] ? 'loading' : 'missing'
        ])
      ))

      setErrors({})
      setApiData({})

      await Promise.all(
        API_SECTIONS.map(async key => {
          if (!endpoints[key]) return

          try {
            const records = await fetchSection(
              key,
              controller.signal,
              stream
            )

            if (controller.signal.aborted) return

            setApiData(previous => ({
              ...previous,
              [key]: records
            }))

            setStatuses(previous => ({
              ...previous,
              [key]: 'ready'
            }))
          } catch (error) {
            if (controller.signal.aborted) return

            setErrors(previous => ({
              ...previous,
              [key]: error.message
            }))

            setStatuses(previous => ({
              ...previous,
              [key]: 'error'
            }))
          }
        })
      )

      if (!controller.signal.aborted) {
        setLastRefresh(new Date().toISOString())
      }
    }

    load()

    return () => controller.abort()
  }, [source, refresh, stream])

  useEffect(() => {
    if (!autoRefresh || source !== 'api') return

    const timer = setInterval(() => {
      setRefresh(value => value + 1)
    }, 15000)

    return () => clearInterval(timer)
  }, [source, autoRefresh])

  const isDemo = source === 'demo'
  const data = isDemo ? demoData : apiData

  const records = key => data[key] || []

  const ready = key =>
    isDemo || statuses[key] === 'ready'

  const devices = records('devices')
  const readings = records('readings')
  const events = records('events')
  const alerts = records('alerts')
  const detections = records('detections')

  const openAlerts = alerts.filter(
    row => row.status === 'New'
  )

  const highAlerts = openAlerts.filter(
    row => row.severity === 'High'
  )

  const onlineDevices = devices.filter(
    row => row.status === 'Online'
  )

  const loading = !isDemo &&
    Object.values(statuses).includes('loading')

  const apiSuccess = API_SECTIONS.filter(
    key => statuses[key] === 'ready'
  ).length

  const filteredDevices = devices.filter(row =>
    (deviceStatus === 'All' || row.status === deviceStatus) &&
    `${row.device_id} ${row.sensor_id} ${row.sensor_type}`
      .toLowerCase()
      .includes(search.toLowerCase())
  )

  const filteredReadings = readings
    .filter(row =>
      telemetryDevice === 'All' ||
      row.device_id === telemetryDevice
    )
    .sort(latestFirst)

  const filteredEvents = events
    .filter(row =>
      eventType === 'All' ||
      row.event_type === eventType
    )
    .sort(latestFirst)

  const filteredAlerts = alerts
    .filter(row =>
      (severity === 'All' || row.severity === severity) &&
      (alertStatus === 'All' || row.status === alertStatus)
    )
    .sort(latestFirst)

  const filteredDetections = detections
    .filter(row =>
      (model === 'All' || row.model_type === model) &&
      (prediction === 'All' || row.prediction === prediction)
    )
    .sort(latestFirst)

  function navigate(nextPage) {
    setPage(nextPage)
    setMobileMenu(false)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  function changeSource(nextSource) {
    if (nextSource === source) return
    setStream('All')
    setModel('All')
    setPrediction('All')
    setApiData({})
    setStatuses({})
    setErrors({})
    setLastRefresh(null)
    setSource(nextSource)
  }

  function refreshData() {
    if (isDemo) {
      setLastRefresh(new Date().toISOString())
    } else {
      setRefresh(value => value + 1)
    }
  }

  function sectionState(key, content) {
    if (isDemo || statuses[key] === 'ready') {
      return content
    }

    if (!endpoints[key]) {
      return (
        <Empty title="Endpoint not configured">
          Configure the approved API URL in .env.local.
        </Empty>
      )
    }

    if (statuses[key] === 'error') {
      return (
        <div className="error-state">
          <Icon name="alert" />
          <strong>Unable to load data</strong>
          <p>{errors[key]}</p>
          <button className="button" onClick={refreshData}>
            <Icon name="refresh" size={16} /> Retry
          </button>
        </div>
      )
    }

    return (
      <div className="loading-state">
        <span className="spinner" />
        Loading data...
      </div>
    )
  }

  function downloadRows(name, rows, columns) {
    exportCsv(
      `${isDemo ? 'demo' : 'api'}-${name}.csv`,
      rows,
      columns.map(column => column.key)
    )
  }

  function renderSensors() {
    return sectionState('readings',
      <div className="sensor-grid">
        {deviceCatalog.map(device => (
          <SensorCard
            key={device.device_id}
            device={device}
            records={readings}
          />
        ))}
      </div>
    )
  }

  function renderOverview() {
    return (
      <>
        <section className="hero">
          <div className="hero-content">
            <span className="eyebrow">
              INDUSTRIAL CYBER DEFENSE PLATFORM
            </span>
            <h1>Security Command<br />Center<span>.</span></h1>
            <p>
              Unified industrial telemetry, security monitoring,
              intelligent detection and post-quantum protection.
            </p>
            <button
              className="button primary"
              onClick={() => navigate('telemetry')}
            >
              Explore telemetry
              <Icon name="chevron" size={17} />
            </button>
          </div>

          <div className="hero-art" aria-hidden="true">
            <div className="orbit orbit-one" />
            <div className="orbit orbit-two" />
            <div className="orbit orbit-three" />
            <div className="hero-shield">
              <Icon name="shield" size={88} />
            </div>
          </div>
        </section>

        <div className="metric-grid">
          <Metric
            label="Registered Devices"
            value={ready('devices') ? devices.length : '—'}
            detail={isDemo ? 'Simulated device list' : 'Backend registry'}
            icon="cpu"
            color="#22d3ee"
          />
          <Metric
            label="Online Devices"
            value={
              ready('devices') && devices.some(
                row => row.status === 'Online' ||
                  row.status === 'Offline'
              )
                ? onlineDevices.length
                : 'Unknown'
            }
            detail="Reported device availability"
            icon="network"
            color="#34d399"
          />
          <Metric
            label="Open Alerts"
            value={ready('alerts') ? openAlerts.length : 'N/A'}
            detail={isDemo ? 'Illustrative alerts' : 'API records'}
            icon="shield"
            color="#a78bfa"
          />
          <Metric
            label="High Severity"
            value={ready('alerts') ? highAlerts.length : 'N/A'}
            detail={isDemo ? 'Demo alert records' : 'Open high alerts'}
            icon="alert"
            color="#fb7185"
          />
        </div>

        <Panel
          title="Industrial Telemetry"
          subtitle={isDemo
            ? 'Synthetic readings for dashboard demonstration'
            : 'Latest available API readings'}
          action={
            <button
              className="button subtle"
              onClick={() => navigate('telemetry')}
            >
              View telemetry
              <Icon name="chevron" size={16} />
            </button>
          }
        >
          {renderSensors()}
        </Panel>

        <div className="two-column">
          <Panel
            title="Recent Security Alerts"
            subtitle={isDemo
              ? 'Illustrative records — not actual detections'
              : 'Latest security detection records'}
          >
            {sectionState('alerts',
              alerts.length ? (
                <div className="alert-list">
                  {[...alerts].sort(latestFirst).slice(0, 3)
                    .map(alert => (
                      <div className="alert-item" key={alert.alert_id}>
                        <div className="alert-icon">
                          <Icon name="shield" />
                        </div>
                        <div className="alert-content">
                          <strong>{alert.alert_type}</strong>
                          <small>
                            {alert.device_id} · {alert.status}
                          </small>
                        </div>
                        <Badge>{alert.severity}</Badge>
                      </div>
                    ))}
                </div>
              ) : (
                <Empty>No alerts returned by this source.</Empty>
              )
            )}
          </Panel>

          <Panel
            title="Integration Readiness"
            subtitle="Current project baseline"
          >
            <div className="status-list">
              <div>
                <span>Telemetry contract</span>
                <Badge>v0.2</Badge>
              </div>
              <div>
                <span>Message ID display</span>
                <Badge>Prepared</Badge>
              </div>
              <div>
                <span>Replay protection</span>
                <Badge>Pending</Badge>
              </div>
              <div>
                <span>PQC experiments</span>
                <Badge>Local results</Badge>
              </div>
            </div>
          </Panel>
        </div>
      </>
    )
  }

  function renderDevices() {
    return (
      <>
        <PageHeading
          label="INDUSTRIAL INFRASTRUCTURE"
          title="IoT Devices"
          description="Monitor device identities and reported availability."
        />

        <div className="sensor-grid">
          {deviceCatalog.map(device => (
            <div className="device-card" key={device.device_id}>
              <div className="device-top">
                <div className="metric-icon"
                  style={{ '--accent': device.color }}>
                  <Icon name="cpu" size={26} />
                </div>
                <Badge>
                  {devices.find(
                    row => row.device_id === device.device_id
                  )?.status || 'Unknown'}
                </Badge>
              </div>

              <h2>{device.name}</h2>
              <p>{device.device_id}</p>

              <div className="device-details">
                <span>Sensor ID</span>
                <strong>{device.sensor_id}</strong>
                <span>Sensor Type</span>
                <strong>{device.sensor_type}</strong>
                <span>Unit</span>
                <strong>{device.unit}</strong>
              </div>

              <div className="topic">
                <span>MQTT TOPIC</span>
                <code>{device.topic}</code>
              </div>
            </div>
          ))}
        </div>

        <Panel title="Device Registry">
          <div className="toolbar">
            <Filter
              label="Device Status"
              value={deviceStatus}
              options={['All', 'Online', 'Offline', 'Unknown']}
              onChange={setDeviceStatus}
            />

            <label className="filter">
              <span>Search</span>
              <div className="search-input">
                <Icon name="search" size={16} />
                <input
                  value={search}
                  placeholder="Search devices..."
                  onChange={event => setSearch(event.target.value)}
                />
              </div>
            </label>

            <button
              className="button subtle"
              onClick={() => {
                setSearch('')
                setDeviceStatus('All')
              }}
            >
              Reset
            </button>
          </div>

          {sectionState('devices',
            <Table columns={deviceColumns} rows={filteredDevices} />
          )}
        </Panel>
      </>
    )
  }

  function renderTelemetry() {
    return (
      <>
        <PageHeading
          label="SENSOR MONITORING"
          title="Industrial Telemetry"
          description={isDemo
            ? 'Explore synthetic sensor history.'
            : 'Explore telemetry returned by the configured API.'}
        />

        {renderSensors()}

        <Panel
          title="Telemetry Records"
          subtitle="Unix timestamps converted to UTC. Optional message IDs are supported."
          action={
            <button
              className="button"
              disabled={!filteredReadings.length}
              onClick={() => downloadRows(
                'telemetry', filteredReadings, telemetryColumns
              )}
            >
              <Icon name="download" size={17} />
              Export CSV
            </button>
          }
        >
          <div className="toolbar">
            <Filter
              label="Device"
              value={telemetryDevice}
              options={[
                'All',
                ...new Set([
                  ...deviceCatalog.map(row => row.device_id),
                  ...readings.map(row => row.device_id)
                ])
              ]}
              onChange={setTelemetryDevice}
            />

            <span className="muted record-count">
              {ready('readings')
                ? `${filteredReadings.length} records`
                : 'Records unavailable'}
            </span>
          </div>

          {sectionState('readings',
            <Table
              columns={telemetryColumns}
              rows={filteredReadings}
            />
          )}
        </Panel>
      </>
    )
  }

  function renderSecurity() {
    return (
      <>
        <PageHeading
          label="SECURITY OPERATIONS"
          title="Security Center"
          description="Separate simulation ground truth from actual detection records."
        />

        <div className="metric-grid">
          <Metric
            label="Security Events"
            value={ready('events') ? events.length : 'N/A'}
            detail="Ground-truth records"
            icon="activity"
            color="#22d3ee"
          />
          <Metric
            label="Open Alerts"
            value={ready('alerts') ? openAlerts.length : 'N/A'}
            detail={isDemo ? 'Demo alerts' : 'Detection records'}
            icon="shield"
            color="#a78bfa"
          />
          <Metric
            label="High Severity"
            value={ready('alerts') ? highAlerts.length : 'N/A'}
            detail="Open high-severity records"
            icon="alert"
            color="#fb7185"
          />
          <Metric
            label="Resolved Alerts"
            value={ready('alerts')
              ? alerts.filter(row => row.status === 'Resolved').length
              : 'N/A'}
            detail="Reported alert status"
            icon="check"
            color="#34d399"
          />
        </div>

        <Panel
          title="Security Events"
          subtitle="Simulation ground truth — not confirmed alerts."
        >
          <div className="toolbar">
            <Filter
              label="Event Type"
              value={eventType}
              options={['All', 'normal', 'attack']}
              onChange={setEventType}
            />
            <button
              className="button"
              disabled={!filteredEvents.length}
              onClick={() => downloadRows(
                'events', filteredEvents, eventColumns
              )}
            >
              <Icon name="download" size={16} />
              Export
            </button>
          </div>

          {sectionState('events',
            <Table columns={eventColumns} rows={filteredEvents} />
          )}
        </Panel>

        <Panel
          title="Security Alerts"
          subtitle={isDemo
            ? 'Fictional alerts for interface testing only.'
            : 'Security detection records returned by the API.'}
        >
          <div className="toolbar">
            <Filter
              label="Severity"
              value={severity}
              options={['All', 'High', 'Medium', 'Low']}
              onChange={setSeverity}
            />
            <Filter
              label="Status"
              value={alertStatus}
              options={['All', 'New', 'Resolved']}
              onChange={setAlertStatus}
            />
            <button
              className="button subtle"
              onClick={() => {
                setSeverity('All')
                setAlertStatus('All')
              }}
            >
              Reset Filters
            </button>
            <button
              className="button"
              disabled={!filteredAlerts.length}
              onClick={() => downloadRows(
                'alerts', filteredAlerts, alertColumns
              )}
            >
              <Icon name="download" size={16} />
              Export
            </button>
          </div>

          {sectionState('alerts',
            <Table columns={alertColumns} rows={filteredAlerts} />
          )}
        </Panel>
      </>
    )
  }

  function renderIntelligence() {
    return (
      <>
        <PageHeading
          label="INTELLIGENT THREAT ANALYTICS"
          title="AI Intelligence"
          description="Classical machine learning and quantum machine learning evaluation."
        />

        <Panel
          title={isDemo ? 'Example predictions' : 'Random Forest predictions'}
          subtitle={isDemo
            ? 'Illustrative outputs for testing filters.'
            : 'Sensor predictions need 20 consecutive readings. Network examples are offline inputs. Scores are uncalibrated. Predictions are separate from security alerts.'}
          action={<button className="button subtle" disabled={!filteredDetections.length}
            onClick={() => downloadRows('predictions', filteredDetections, predictionColumns)}>
            Export CSV
          </button>}
        >
          <div className="toolbar">
            {isDemo && <Filter
              label="Model"
              value={model}
              options={['All', 'Classical ML', 'Quantum ML']}
              onChange={setModel}
            />}
            {!isDemo && endpoints.detections === '/api/detections' && (
              <Filter
                label="Source"
                value={stream}
                options={['All', 'sensor', 'network']}
                onChange={setStream}
              />
            )}
            <Filter
              label="Prediction"
              value={prediction}
              options={isDemo ? ['All', 'Normal', 'Attack', 'Suspicious'] : ['All', 'Normal', 'Attack']}
              onChange={setPrediction}
            />
            <button
              className="button subtle"
              onClick={() => {
                setModel('All')
                setStream('All')
                setPrediction('All')
              }}
            >
              Reset Filters
            </button>
          </div>

          {sectionState('detections',
            detections.length
              ? <Table columns={predictionColumns} rows={filteredDetections} />
              : <Empty title="No predictions received">
                  A missing result does not mean normal behavior.
                </Empty>
          )}
        </Panel>

        <ResearchResults />
        {!isDemo && endpoints.mlMetrics && <Panel
          title="Model performance from API"
          subtitle="Offline evaluations grouped by experiment. Batch times and scores use different evaluation sets."
        >
          {sectionState('mlMetrics',
            records('mlMetrics').length ? (
              <Table
                columns={metricColumns}
                rows={records('mlMetrics')}
              />
            ) : (
              <Empty title="Awaiting model evaluation">
                Accuracy, precision, recall, F1-score and inference
                latency will appear when measured results are available.
              </Empty>
            )
          )}
        </Panel>}
      </>
    )
  }

  function renderQuantum() {
    const local = isDemo || !endpoints.pqcBenchmarks
    const rows = local ? localBenchmarkReport.benchmarks : records('pqcBenchmarks')
    const report = localBenchmarkReport
    const total = rows.reduce((sum, row) => sum + row.iterations, 0)
    const comparisons = rows.filter(row => row.algorithm === 'PQC Secure Telemetry')
    const maxP95 = Math.max(1, ...comparisons.map(row => row.p95_ms))
    return (
      <>
        <PageHeading
          label="NEXT-GENERATION CRYPTOGRAPHY"
          title="Quantum Security Lab"
          description="Post-quantum cryptographic research and experimental performance evaluation."
        />

        <div className="quantum-banner">
          <div className="quantum-symbol">
            <Icon name="atom" size={65} />
          </div>
          <div>
            <span className="eyebrow">POST-QUANTUM CRYPTOGRAPHY</span>
            <h2>Quantum-Resistant Architecture</h2>
            <p>
              Local research implementation of ML-KEM key establishment, ML-DSA signatures
              and AES-GCM authenticated encryption.
            </p>
            <Badge>Experimental integration</Badge>
          </div>
        </div>

        <div className="sensor-grid">
          {pqcAlgorithms.map(algorithm => (
            <article
              className="algorithm-card"
              key={algorithm.name}
              style={{ '--accent': algorithm.color }}
            >
              <div className="metric-icon">
                <Icon name="lock" size={24} />
              </div>

              <span className="eyebrow">{algorithm.category}</span>
              <h2>{algorithm.name}</h2>
              <p>{algorithm.description}</p>

              <div className="operations">
                {algorithm.operations.map(operation => (
                  <div key={operation}>
                    <span className="operation-dot" />
                    {operation}
                  </div>
                ))}
              </div>

              <Badge>{local ? 'Local measurements' : 'API research mode'}</Badge>

              <a
                className="standard-link"
                href={algorithm.link}
                target="_blank"
                rel="noreferrer"
              >
                {algorithm.standard}
                <Icon name="chevron" size={15} />
              </a>
            </article>
          ))}
        </div>

        <Panel title="Protected JSON messages"
          subtitle="Local experiment · signed synthetic readings · includes Base64 and JSON, excludes MQTT and database time"
          action={<button className="button subtle" onClick={() =>
            exportCsv('local-envelope.csv', envelope.benchmarks, benchmarkColumns.map(c => c.key))}>
            Export CSV
          </button>}>
          <Table columns={benchmarkColumns} rows={envelope.benchmarks} />
          <p className="muted">{envelope.protocol} · {envelope.environment.system} · Python {envelope.environment.python} · {formatTimestamp(envelope.generated_at)}.
            {' '}The live simulator still uses HMAC v0.2.</p>
        </Panel>

        {local && (
          <>
            <Panel title="Local Benchmark Snapshot" subtitle="Measured locally using synthetic telemetry; not live network performance.">
              <div className="metric-grid">
                <Metric label="Measured executions" value={total.toLocaleString()} detail="Excludes warmup runs" icon="activity" color="#22d3ee" />
                <Metric label="Operations" value={rows.length} detail="Measured operations" icon="cpu" color="#a78bfa" />
                <Metric label="Iterations" value={report.iterations_per_operation} detail="Per operation" icon="clock" color="#34d399" />
                <Metric label="Sample payload" value={`${report.sample_payload_bytes} B`} detail="v0.3 preview sample" icon="network" color="#fbbf24" />
              </div>
              <p className="muted">Generated: {report.generated_at} · {report.environment.system} · {report.environment.architecture} · Python {report.environment.python} · pqcrypto {report.environment.pqcrypto} · cryptography {report.environment.cryptography}</p>
            </Panel>
            <Panel title="Secure Telemetry Performance" subtitle="Average, median and P95 on a common linear scale (ms).">
              {comparisons.map(row => (
                <div className="pqc-comparison" key={row.id}>
                  <h3>{row.operation}</h3>
                  {[['Average', 'latency_ms', '#22d3ee'], ['Median', 'median_ms', '#a78bfa'], ['P95', 'p95_ms', '#34d399']].map(([label, key, color]) => (
                    <div className="pqc-bar-row" key={key}>
                      <span>{label}</span>
                      <div className="pqc-track"><div style={{ width: `${row[key] / maxP95 * 100}%`, background: color }} /></div>
                      <strong>{row[key].toFixed(3)} ms</strong>
                    </div>
                  ))}
                  <p className="muted">Original: {row.input_bytes} B · Protected: {row.output_bytes} B · Overhead: {row.overhead_bytes} B</p>
                </div>
              ))}
              <p className="muted">Timing differences cannot be attributed solely to message ID. Fresh keys and signatures are included.</p>
            </Panel>
            <Panel title="Research Limitations" subtitle="Scope of the local experiment">
              <ul className="pqc-limitations">{report.limitations.map(item => <li key={item}>{item}</li>)}</ul>
            </Panel>
          </>
        )}

        <Panel
          title={local ? 'Local cryptography results' : 'API cryptography results'}
          subtitle={local ? 'Recorded on Windows. Primitive byte counts include key material. Raw totals exclude JSON framing.' : 'Recorded offline benchmark measurements from the project API.'}
          action={<button className="button" disabled={!rows.length}
            onClick={() => exportCsv(local ? 'local-pqc.csv' : 'api-pqc.csv',
              rows, benchmarkColumns.map(c => c.key))}>
            Export Results
          </button>}
        >
          {local ? <Table columns={benchmarkColumns} rows={rows} /> :
            sectionState('pqcBenchmarks', rows.length
              ? <Table columns={benchmarkColumns} rows={rows} />
              : <Empty title="No benchmark results returned" />)}
        </Panel>
      </>
    )
  }

  function renderIntegration() {
    return (
      <>
        <PageHeading
          label="SYSTEM INTEROPERABILITY"
          title="Integration Center"
          description="Shared data contracts, API readiness and message identity compatibility."
        />

        <div className="metric-grid">
          <Metric
            label="Current Contract"
            value="v0.2"
            detail="Current integration baseline"
            icon="network"
            color="#22d3ee"
          />
          <Metric
            label="Accepted Records"
            value={integrationEvidence.accepted}
            detail="Historical TC-13 evidence"
            icon="activity"
            color="#34d399"
          />
          <Metric
            label="Tested Devices"
            value={integrationEvidence.devices}
            detail="17 records per device"
            icon="cpu"
            color="#a78bfa"
          />
          <Metric
            label="Integration Test"
            value="TC-13"
            detail="Reported PASS"
            icon="check"
            color="#34d399"
          />
        </div>

        <Panel
          title="Message Identity & Replay Protection"
          subtitle="Proposed v0.3 support — pending shared contract approval."
        >
          <div className="status-list">
            <div>
              <span>v0.2 telemetry compatibility</span>
              <Badge>Prepared</Badge>
            </div>
            <div>
              <span>Optional message_id display</span>
              <Badge>Prepared</Badge>
            </div>
            <div>
              <span>Backend duplicate detection</span>
              <Badge>Pending</Badge>
            </div>
            <div>
              <span>Replay protection enforcement</span>
              <Badge>Pending</Badge>
            </div>
          </div>

          <div className="preview-box">
            <div className="preview-heading">
              <div>
                <h3>Contract Compatibility Preview</h3>
                <p>Display-only fixture, not a signed MQTT message.</p>
              </div>

              <div className="segmented">
                <button
                  className={!previewV03 ? 'selected' : ''}
                  onClick={() => setPreviewV03(false)}
                >
                  v0.2
                </button>
                <button
                  className={previewV03 ? 'selected' : ''}
                  onClick={() => setPreviewV03(true)}
                >
                  v0.3 Preview
                </button>
              </div>
            </div>

            <pre>
              {JSON.stringify(
                previewV03
                  ? messageIdPreview
                  : demoData.readings[0],
                null,
                2
              )}
            </pre>

            <Table
              columns={telemetryColumns}
              rows={[
                previewV03
                  ? messageIdPreview
                  : demoData.readings[0]
              ]}
            />
          </div>
        </Panel>

        <Panel
          title="API Connection Status"
          subtitle="Read-only dashboard endpoints must be approved by the backend team."
        >
          <div className="status-list">
            {API_SECTIONS.map(key => (
              <div key={key}>
                <span>{key}</span>
                <Badge>
                  {!endpoints[key]
                    ? 'Not configured'
                    : isDemo
                      ? 'Configured'
                      : statuses[key] || 'Pending'}
                </Badge>
              </div>
            ))}
          </div>
        </Panel>

        <Panel
          title="Integration References"
          subtitle="Team documents and reported simulator baseline."
        >
          <div className="reference-links">
            <a
              href="https://github.com/Q-iot-project/Q-IoT-Sentinel/blob/main/docs/integration/data-contract.md"
              target="_blank"
              rel="noreferrer"
            >
              Data Contract v0.2
              <Icon name="chevron" />
            </a>
            <a
              href="https://github.com/Q-iot-project/Q-IoT-Sentinel/tree/2f6c97a/iot_simulation"
              target="_blank"
              rel="noreferrer"
            >
              IoT Simulator — 2f6c97a
              <Icon name="chevron" />
            </a>
          </div>
        </Panel>
      </>
    )
  }

  const pageRenderers = {
    overview: renderOverview,
    devices: renderDevices,
    telemetry: renderTelemetry,
    security: renderSecurity,
    intelligence: renderIntelligence,
    quantum: renderQuantum,
    integration: renderIntegration
  }

  return (
    <div className="app-shell">
      {mobileMenu && (
        <button
          className="mobile-overlay"
          aria-label="Close navigation"
          onClick={() => setMobileMenu(false)}
        />
      )}

      <aside className={`sidebar ${mobileMenu ? 'open' : ''}`}>
        <div className="brand">
          <div className="brand-logo">
            <Icon name="shield" size={29} />
          </div>
          <div>
            <strong>Q-IoT <span>Sentinel</span></strong>
            <small>SECURITY PLATFORM</small>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav className="sidebar-nav">
          {navigation.map(([key, label, icon]) => (
            <button
              key={key}
              className={page === key ? 'active' : ''}
              aria-current={page === key ? 'page' : undefined}
              onClick={() => navigate(key)}
            >
              <Icon name={icon} />
              <span>{label}</span>
              {page === key && (
                <span className="active-indicator" />
              )}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="workspace-card">
            <Icon name="atom" size={25} />
            <strong>Research Environment</strong>
            <small>Graduation Project · v0.2</small>
          </div>
          <p>Q-IoT Sentinel © 2026</p>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            <button
              className="mobile-toggle"
              aria-label="Open navigation"
              onClick={() => setMobileMenu(true)}
            >
              <Icon name="menu" />
            </button>
            <span>Workspace</span>
            <Icon name="chevron" size={14} />
            <strong>
              {navigation.find(item => item[0] === page)?.[1]}
            </strong>
          </div>

          <div className="topbar-actions">
            <div className="segmented">
              <button
                className={isDemo ? 'selected' : ''}
                onClick={() => changeSource('demo')}
              >
                Demo
              </button>
              <button
                className={!isDemo ? 'selected' : ''}
                disabled={!configuredCount}
                title={!configuredCount
                  ? 'Configure approved API endpoints first'
                  : 'Use configured API endpoints'}
                onClick={() => changeSource('api')}
              >
                API
              </button>
            </div>

            <button
              className="icon-button"
              title="Refresh data"
              aria-label="Refresh data"
              onClick={refreshData}
            >
              <span className={loading ? 'rotating' : ''}>
                <Icon name="refresh" size={18} />
              </span>
            </button>

            <div className="avatar" title="Research workspace">
              Q
            </div>
          </div>
        </header>

        <div className="content">
          <div className="source-bar">
            <div className="source-label">
              <span className={`source-dot ${isDemo ? 'demo' : ''}`} />
              <strong>
                {isDemo ? 'DEMONSTRATION MODE' : 'API MODE'}
              </strong>
              <span>
                {isDemo
                  ? 'Synthetic monitoring data; Quantum Lab uses local measurements'
                  : `${apiSuccess}/${configuredCount} endpoints loaded`}
              </span>
            </div>

            <div className="source-controls">
              {!isDemo && (
                <label className="auto-refresh">
                  <input
                    type="checkbox"
                    checked={autoRefresh}
                    onChange={event =>
                      setAutoRefresh(event.target.checked)
                    }
                  />
                  Auto refresh
                </label>
              )}

              <span className="refresh-time">
                <Icon name="clock" size={15} />
                {lastRefresh
                  ? formatTimestamp(lastRefresh)
                  : 'Not refreshed'}
              </span>
            </div>
          </div>

          {pageRenderers[page]()}

          <footer className="footer">
            <span>Q-IoT Sentinel · Research Prototype</span>
            <span>Contract v0.2 · v0.3 preview</span>
          </footer>
        </div>
      </main>
    </div>
  )
}

function PageHeading({ label, title, description }) {
  return (
    <div className="page-heading">
      <span className="eyebrow">{label}</span>
      <h1>{title}<span>.</span></h1>
      <p>{description}</p>
    </div>
  )
}

export default App
