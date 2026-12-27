
const env = import.meta.env ?? {}

const endpointKeys = {
  devices: 'VITE_DEVICES_API_URL',
  readings: 'VITE_READINGS_API_URL',
  events: 'VITE_SECURITY_EVENTS_API_URL',
  alerts: 'VITE_ALERTS_API_URL',
  detections: 'VITE_DETECTIONS_API_URL',
  mlMetrics: 'VITE_ML_METRICS_API_URL',
  pqcBenchmarks: 'VITE_PQC_BENCHMARKS_API_URL'
}

export const API_SECTIONS = Object.keys(endpointKeys)

const localPaths = {
  devices: 'devices', readings: 'readings', detections: 'detections',
  events: 'security-events', alerts: 'alerts',
  mlMetrics: 'ml-metrics', pqcBenchmarks: 'pqc-benchmarks'
}

export const endpoints = Object.fromEntries(
  Object.entries(endpointKeys).map(([key, envKey]) => [
    key,
    env[envKey]?.trim() || (env.DEV ? '/api/' + localPaths[key] : '')
  ])
)

const allowedFields = {
  devices: [
    'device_id', 'sensor_id', 'sensor_type',
    'name', 'unit', 'status', 'last_seen'
  ],
  readings: [
    'device_id', 'sensor_id', 'sensor_type',
    'id', 'value', 'unit', 'timestamp', 'received_at', 'message_id'
  ],
  events: [
    'event_id', 'device_id', 'event_type',
    'attack_type', 'ground_truth_label',
    'timestamp', 'source'
  ],
  alerts: [
    'alert_id', 'device_id', 'alert_type',
    'severity', 'status', 'timestamp', 'source'
  ],
  detections: [
    'prediction_id', 'device_id', 'input_event_id', 'telemetry_id', 'source',
    'model_type', 'model_version', 'prediction',
    'score', 'score_type', 'timestamp'
  ],
  mlMetrics: [
    'id', 'model', 'model_type', 'model_version',
    'accuracy', 'precision', 'recall',
    'f1', 'latency_ms'
  ],
  pqcBenchmarks: [
    'id', 'algorithm', 'operation', 'latency_ms',
    'input_bytes', 'output_bytes',
    'overhead_bytes', 'iterations', 'status', 'median_ms', 'p95_ms'
  ]
}

function normalizeDeviceStatus(value) {
  if (typeof value !== 'string') {
    return 'Unknown'
  }

  switch (value.trim().toLowerCase()) {
    case 'online':
      return 'Online'
    case 'offline':
      return 'Offline'
    default:
      return 'Unknown'
  }
}

export function normalizeSection(section, payload) {
  if (!Object.hasOwn(allowedFields, section)) {
    throw new Error('Unsupported API section')
  }

  if (section === 'pqcBenchmarks' && Array.isArray(payload?.benchmarks)) {
    payload = payload.benchmarks
  }

  const records = Array.isArray(payload)
    ? payload
    : Array.isArray(payload?.[section])
      ? payload[section]
      : Array.isArray(payload?.records)
        ? payload.records
        : null

  if (!records) {
    throw new Error('Unsupported API response format')
  }

  return records.map(record => {
    if (
      !record ||
      typeof record !== 'object' ||
      Array.isArray(record)
    ) {
      throw new Error('Invalid record format')
    }

    const safe = {}

    for (const key of allowedFields[section]) {
      const value = record[key]

      if (
        value === null ||
        typeof value === 'string' ||
        typeof value === 'number' ||
        typeof value === 'boolean'
      ) {
        safe[key] = value
      }
    }

    if (section === 'devices') {
      safe.status = normalizeDeviceStatus(safe.status)
    }

    if (section === 'readings') {
      if (
        !safe.device_id ||
        !safe.sensor_id ||
        !safe.sensor_type ||
        !safe.unit ||
        typeof safe.value !== 'number' ||
        !Number.isFinite(safe.value) ||
        !Number.isInteger(safe.timestamp)
      ) {
        throw new Error('Invalid telemetry record')
      }
    }

    if (section === 'detections' && (
      !safe.prediction_id || !safe.device_id || !safe.model_type ||
      !safe.prediction || !Number.isFinite(timestampValue(safe.timestamp)) ||
      (safe.score != null && !Number.isFinite(safe.score))
    )) {
      throw new Error('Invalid prediction record')
    }

    if (section === 'pqcBenchmarks' && (
      !safe.algorithm || !safe.operation || !Number.isFinite(safe.latency_ms) ||
      safe.latency_ms < 0 || !Number.isInteger(safe.iterations) || safe.iterations < 1
    )) {
      throw new Error('Invalid benchmark record')
    }

    return safe
  })
}

export async function fetchSection(section, signal, stream = 'All') {
  let url = endpoints[section]
  if (section === 'detections' && url === '/api/detections' && stream !== 'All') {
    url += '?source=' + encodeURIComponent(stream)
  }

  if (!url) {
    throw new Error('Endpoint not configured')
  }

  const response = await fetch(url, {
    method: 'GET',
    signal,
    cache: 'no-store',
    headers: {
      Accept: 'application/json'
    }
  })

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`)
  }

  const payload = await response.json()

  return normalizeSection(section, payload)
}

export function timestampValue(value) {
  if (value === null || value === undefined) {
    return NaN
  }

  return typeof value === 'number'
    ? value * 1000
    : Date.parse(value)
}

export function formatTimestamp(value) {
  const time = timestampValue(value)

  if (!Number.isFinite(time)) {
    return 'Unknown'
  }

  const date = new Date(time)

  if (Number.isNaN(date.getTime())) {
    return 'Unknown'
  }

  return date.toISOString()
    .replace('T', ' ')
    .replace(/(?:\.000)?Z$/, ' UTC')
}

export function latestFirst(a, b) {
  const first = timestampValue(a.timestamp)
  const second = timestampValue(b.timestamp)

  return (Number.isFinite(second) ? second : 0) -
    (Number.isFinite(first) ? first : 0)
}

export function exportCsv(filename, records, fields) {
  const escape = value => {
    let text = String(value ?? '')

    // Reduce spreadsheet formula injection risks.
    if (/^\s*[=+\-@\t\r]/.test(text)) {
      text = "'" + text
    }

    return '"' + text.replaceAll('"', '""') + '"'
  }

  const lines = [
    fields.map(escape).join(','),
    ...records.map(record =>
      fields.map(field => escape(record[field])).join(',')
    )
  ]

  const blob = new Blob(
    ['\uFEFF', lines.join('\r\n')],
    { type: 'text/csv;charset=utf-8;' }
  )

  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')

  link.href = url
  link.download = filename

  document.body.appendChild(link)
  link.click()
  link.remove()

  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
