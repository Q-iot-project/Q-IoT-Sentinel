
import localBenchmarkReport from './benchmark_results.json'

export { localBenchmarkReport }


export const deviceCatalog = [
  {
    device_id: 'device01',
    sensor_id: 'temp_sensor_01',
    sensor_type: 'temperature',
    name: 'Temperature',
    unit: 'C',
    min: 20,
    max: 35,
    color: '#22d3ee',
    topic: 'qiot/telemetry/device01/temperature',
    status: 'Unknown'
  },
  {
    device_id: 'device02',
    sensor_id: 'pressure_sensor_01',
    sensor_type: 'pressure',
    name: 'Pressure',
    unit: 'bar',
    min: 2,
    max: 6,
    color: '#a78bfa',
    topic: 'qiot/telemetry/device02/pressure',
    status: 'Unknown'
  },
  {
    device_id: 'device03',
    sensor_id: 'flow_sensor_01',
    sensor_type: 'water-flow',
    name: 'Water Flow',
    unit: 'L/min',
    min: 10,
    max: 50,
    color: '#34d399',
    topic: 'qiot/telemetry/device03/water-flow',
    status: 'Unknown'
  }
]

const sampleValues = [
  [23.2, 24.1, 23.8, 25.2, 24.7, 26.1, 25.6],
  [3.1, 3.5, 3.3, 4.1, 3.8, 4.5, 4.2],
  [22, 27, 25, 34, 29, 36, 32.5]
]

const baseTimestamp = 1795771800

// Synthetic UI fixtures, not captured telemetry.
const readings = deviceCatalog.flatMap((device, i) =>
  sampleValues[i].map((value, j) => ({
    device_id: device.device_id,
    sensor_id: device.sensor_id,
    sensor_type: device.sensor_type,
    value,
    unit: device.unit,
    timestamp: baseTimestamp + j * 60
  }))
)

export const demoData = {
  devices: deviceCatalog,
  readings,

  events: [
    {
      event_id: 'demo-evt-001',
      device_id: 'device01',
      event_type: 'normal',
      attack_type: null,
      ground_truth_label: 'normal',
      timestamp: '2026-11-27T09:30:00Z',
      source: 'simulation'
    },
    {
      event_id: 'demo-evt-002',
      device_id: 'device02',
      event_type: 'attack',
      attack_type: 'Sensor Manipulation',
      ground_truth_label: 'attack',
      timestamp: '2026-11-27T09:31:00Z',
      source: 'simulation'
    },
    {
      event_id: 'demo-evt-003',
      device_id: 'device03',
      event_type: 'attack',
      attack_type: 'Replay Attack',
      ground_truth_label: 'attack',
      timestamp: '2026-11-27T09:32:00Z',
      source: 'simulation'
    }
  ],

  // Fictional fixtures for testing UI filters.
  // Not actual security detections.
  alerts: [
    {
      alert_id: 'demo-alert-001',
      device_id: 'device01',
      alert_type: 'Example Integrity Alert',
      severity: 'High',
      status: 'New',
      timestamp: '2026-11-27T09:33:00Z',
      source: 'demo'
    },
    {
      alert_id: 'demo-alert-002',
      device_id: 'device02',
      alert_type: 'Example Rate Alert',
      severity: 'Medium',
      status: 'New',
      timestamp: '2026-11-27T09:34:00Z',
      source: 'demo'
    },
    {
      alert_id: 'demo-alert-003',
      device_id: 'device03',
      alert_type: 'Example Availability Alert',
      severity: 'Low',
      status: 'Resolved',
      timestamp: '2026-11-27T09:35:00Z',
      source: 'demo'
    }
  ],

  // Illustrative outputs, not trained model results.
  detections: [
    {
      prediction_id: 'demo-pred-001',
      device_id: 'device01',
      input_event_id: 'demo-evt-001',
      model_type: 'Classical ML',
      prediction: 'Normal',
      timestamp: '2026-11-27T09:36:00Z'
    },
    {
      prediction_id: 'demo-pred-002',
      device_id: 'device02',
      input_event_id: 'demo-evt-002',
      model_type: 'Quantum ML',
      prediction: 'Suspicious',
      timestamp: '2026-11-27T09:37:00Z'
    }
  ],

  mlMetrics: [],
  pqcBenchmarks: localBenchmarkReport.benchmarks
}

export const pqcAlgorithms = [
  {
    name: 'ML-KEM',
    standard: 'NIST FIPS 203',
    category: 'KEY ESTABLISHMENT',
    description: 'Post-quantum key encapsulation',
    operations: ['Key Generation', 'Encapsulation', 'Decapsulation'],
    color: '#22d3ee',
    link: 'https://csrc.nist.gov/pubs/fips/203/final'
  },
  {
    name: 'ML-DSA',
    standard: 'NIST FIPS 204',
    category: 'DIGITAL SIGNATURES',
    description: 'Post-quantum message authentication',
    operations: ['Key Generation', 'Signing', 'Verification'],
    color: '#a78bfa',
    link: 'https://csrc.nist.gov/pubs/fips/204/final'
  },
  {
    name: 'AES-GCM',
    standard: 'NIST SP 800-38D',
    category: 'AUTHENTICATED ENCRYPTION',
    description: 'Symmetric confidentiality and integrity',
    operations: ['Encryption', 'Decryption', 'Tamper Detection'],
    color: '#34d399',
    link: 'https://csrc.nist.gov/pubs/sp/800/38/d/final'
  }
]

export const integrationEvidence = {
  test: 'TC-13',
  accepted: 51,
  devices: 3,
  perDevice: 17,
  result: 'Reported PASS',
  commit: '2f6c97a'
}

export const messageIdPreview = {
  ...readings[0],
  message_id: '550e8400-e29b-41d4-a716-446655440000'
}
